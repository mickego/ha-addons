"""Persistent scheduler: run heater/engine/lock commands at a time or after a timer."""

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any
import uuid

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import VolvoApiError
from .const import (
    CONF_LEAD_TABLE_ENGINE,
    CONF_LEAD_TABLE_HEAT,
    CONF_MAX_TEMP_ENGINE,
    CONF_MAX_TEMP_HEAT,
    CONF_OUTDOOR,
    DOMAIN,
)
from .notifier import async_notify_job
from .coordinator import VolvoConfigEntry, schedule_post_command_refresh
from .schedule_logic import (
    ACTIONS,
    AUTO_MAX_LEAD,
    Job,
    ScheduleError,
    auto_lead_minutes,
    parse_lead_table,
    plan,
    plan_auto,
    reschedule,
    too_warm,
)

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
MAX_JOBS = 20
RETRY_DELAY = 60  # seconds, one retry if the car/API was busy
EVENT_FIRED = f"{DOMAIN}_schedule_fired"


def signal(entry_id: str) -> str:
    """Dispatcher signal for schedule changes."""
    return f"{DOMAIN}_schedule_{entry_id}"


class VolvoScheduler:
    """Keeps a list of jobs, survives restarts and fires them on time."""

    def __init__(self, hass: HomeAssistant, entry: VolvoConfigEntry) -> None:
        """Initialize."""
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, STORE_VERSION, f"{DOMAIN}_{entry.entry_id}_schedule"
        )
        self._jobs: dict[str, Job] = {}
        self._unsubs: dict[str, CALLBACK_TYPE] = {}
        self._committed: set[str] = set()  # auto jobs whose start time is final

    @property
    def jobs(self) -> list[Job]:
        """Return jobs, soonest first."""
        return sorted(self._jobs.values(), key=lambda j: j.run_at)

    async def async_load(self) -> None:
        """Load stored jobs and arm them. Overdue one-off jobs are dropped."""
        stored = await self._store.async_load() or {}
        now = dt_util.utcnow()
        for raw in stored.get("jobs", []):
            try:
                job = Job.from_dict(raw)
            except (KeyError, ValueError):
                continue
            if job.auto and job.ready and job.run_at <= now < job.ready:
                pass  # woke up before ready: still worth starting
            elif job.run_at <= now:
                # Missed while HA was down. Repeating jobs move on; one-offs
                # are dropped rather than firing late (a heater hours late
                # is worse than none).
                if reschedule(job, now, dt_util.get_default_time_zone()) is None:
                    continue
            self._jobs[job.id] = job
            self._arm(job)
        await self._async_save()

    @callback
    def async_unload(self) -> None:
        """Disarm all timers (jobs stay stored)."""
        for unsub in self._unsubs.values():
            unsub()
        self._unsubs.clear()

    async def async_add(
        self,
        action: str,
        *,
        in_minutes: float | None = None,
        at: str | None = None,
        repeat: str = "none",
        lead_minutes: float = 0,
        auto_lead: bool = False,
    ) -> Job:
        """Create a job. Raises ScheduleError for invalid input."""
        if len(self._jobs) >= MAX_JOBS:
            raise ScheduleError(f"at most {MAX_JOBS} scheduled actions")
        required = ACTIONS.get(action, ("", None))[0]
        if required and required not in self.entry.runtime_data.context.supported_commands:
            raise ScheduleError(f"this car does not support {action}")

        now = dt_util.utcnow()
        tz = dt_util.get_default_time_zone()
        ready = None
        if auto_lead:
            if at is None or in_minutes is not None or lead_minutes:
                raise ScheduleError("auto lead needs a clock time (at) and no lead_minutes")
            run_at, ready, local_time = plan_auto(now=now, tz=tz, action=action, at=at, repeat=repeat)
            ready = ready.astimezone(dt_util.UTC)
        else:
            run_at, local_time = plan(
                now=now,
                tz=tz,
                action=action,
                in_minutes=in_minutes,
                at=at,
                repeat=repeat,
                lead_minutes=lead_minutes,
            )
        job = Job(
            id=uuid.uuid4().hex[:8],
            action=action,
            run_at=run_at.astimezone(dt_util.UTC),
            repeat=repeat,
            local_time=local_time,
            lead=lead_minutes,
            auto=auto_lead,
            ready=ready,
        )
        self._jobs[job.id] = job
        self._arm(job)
        await self._async_save()
        return job

    async def async_cancel(self, job_id: str | None = None) -> int:
        """Cancel one job, or all of them if no id is given."""
        ids = [job_id] if job_id else list(self._jobs)
        removed = 0
        for jid in ids:
            if self._jobs.pop(jid, None) is not None:
                if unsub := self._unsubs.pop(jid, None):
                    unsub()
                removed += 1
        if removed:
            await self._async_save()
        return removed

    # ---- internals ---------------------------------------------------------

    def _arm(self, job: Job) -> None:
        if unsub := self._unsubs.pop(job.id, None):
            unsub()

        async def _fire(_now: datetime) -> None:
            await self._async_fire(job.id)

        self._unsubs[job.id] = async_track_point_in_utc_time(
            self.hass, _fire, job.run_at
        )

    async def _async_fire(self, job_id: str) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        self._unsubs.pop(job_id, None)

        skipped_temp: float | None = None
        if job.auto and job.ready and job_id not in self._committed:
            # Stage 1: read the temperature now and start at the right moment.
            temp = self.outdoor_temperature()
            if too_warm(temp, self.max_start_temperature(job.action)):
                skipped_temp = temp  # warm enough outside: no need to start
            else:
                lead = auto_lead_minutes(temp, table=self.lead_table(job.action))
                target = job.ready - timedelta(minutes=min(lead, AUTO_MAX_LEAD))
                if target > dt_util.utcnow() + timedelta(seconds=10):
                    self._committed.add(job_id)
                    job.run_at = target
                    self._arm(job)
                    await self._async_save()
                    return
        self._committed.discard(job_id)

        if skipped_temp is not None:
            success, status = False, "skipped_warm"
        else:
            success, status = await self._async_run(job)
            if not success:
                await asyncio.sleep(RETRY_DELAY)
                if job_id in self._jobs:  # not cancelled meanwhile
                    success, status = await self._async_run(job)

        self.hass.bus.async_fire(
            EVENT_FIRED,
            {
                "entry_id": self.entry.entry_id,
                "job": job.as_dict(),
                "success": success,
                "status": status,
                "skipped": skipped_temp is not None,
                "outdoor_temperature": skipped_temp,
            },
        )
        if not success and skipped_temp is None:
            _LOGGER.warning("Scheduled %s failed: %s", job.action, status)
        await async_notify_job(
            self.hass, self.entry, job.action, success, status, skipped_temp
        )

        if job_id in self._jobs:
            if reschedule(job, dt_util.utcnow(), dt_util.get_default_time_zone()):
                self._arm(job)
            else:
                self._jobs.pop(job_id, None)
        await self._async_save()

    def lead_table(self, action: str) -> list[tuple[float, float]]:
        """The user's temperature -> lead-time table for an action (default if unset/invalid)."""
        key = {
            "climatization-start": CONF_LEAD_TABLE_HEAT,
            "engine-start": CONF_LEAD_TABLE_ENGINE,
        }.get(action)
        try:
            return parse_lead_table(self.entry.options.get(key) if key else None)
        except ScheduleError:
            return parse_lead_table(None)

    def max_start_temperature(self, action: str) -> float | None:
        """The "don't start above this outdoor temperature" limit for an action."""
        key = {
            "climatization-start": CONF_MAX_TEMP_HEAT,
            "engine-start": CONF_MAX_TEMP_ENGINE,
        }.get(action)
        value = self.entry.options.get(key) if key else None
        return None if value in (None, "") else float(value)

    def outdoor_temperature(self) -> float | None:
        """Outdoor temperature in deg C from the configured entity, if any."""
        entity_id = str(self.entry.options.get(CONF_OUTDOOR, "") or "")
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None:
            return None
        raw = state.attributes.get("temperature") if entity_id.startswith("weather.") else state.state
        unit = (
            state.attributes.get("temperature_unit")
            if entity_id.startswith("weather.")
            else state.attributes.get("unit_of_measurement")
        )
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        return (value - 32) * 5 / 9 if unit == "°F" else value

    async def _async_run(self, job: Job) -> tuple[bool, str]:
        body = ACTIONS[job.action][1]
        try:
            result = await self.entry.runtime_data.context.api.async_execute_command(
                job.action, body
            )
        except VolvoApiError as ex:
            return False, ex.message or str(ex.status or "error")
        if result.ok:
            schedule_post_command_refresh(self.entry)
        return result.ok, result.invoke_status

    async def _async_save(self) -> None:
        await self._store.async_save({"jobs": [j.as_dict() for j in self._jobs.values()]})
        async_dispatcher_send(self.hass, signal(self.entry.entry_id))
