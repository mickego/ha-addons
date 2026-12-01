"""Pure scheduling helpers (no Home Assistant imports, so they are unit-testable)."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta, tzinfo

# Actions the scheduler may run: command slug -> (required command key, body).
ACTIONS: dict[str, tuple[str, dict | None]] = {
    "climatization-start": ("CLIMATIZATION_START", None),
    "climatization-stop": ("CLIMATIZATION_STOP", None),
    "engine-start": ("ENGINE_START", {"runtimeMinutes": 15}),
    "engine-stop": ("ENGINE_STOP", None),
    "lock": ("LOCK", None),
}

REPEATS = ("none", "daily", "weekdays", "weekends")
MAX_DELAY_MINUTES = 7 * 24 * 60


class ScheduleError(ValueError):
    """The requested schedule is invalid."""


@dataclass(slots=True)
class Job:
    """One scheduled action."""

    id: str
    action: str
    run_at: datetime  # timezone-aware, UTC
    repeat: str = "none"
    local_time: str | None = None  # "HH:MM" in the home time zone, for repeats

    def as_dict(self) -> dict:
        """Serialize."""
        return {
            "id": self.id,
            "action": self.action,
            "run_at": self.run_at.isoformat(),
            "repeat": self.repeat,
            "local_time": self.local_time,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "Job":
        """Deserialize."""
        return cls(
            id=raw["id"],
            action=raw["action"],
            run_at=datetime.fromisoformat(raw["run_at"]),
            repeat=raw.get("repeat", "none"),
            local_time=raw.get("local_time"),
        )


def _day_allowed(day: datetime, repeat: str) -> bool:
    if repeat == "weekdays":
        return day.weekday() < 5
    if repeat == "weekends":
        return day.weekday() >= 5
    return True


def next_occurrence(
    now: datetime, at: time, repeat: str, tz: tzinfo
) -> datetime:
    """Return the next local time `at` after `now`, honouring the repeat rule."""
    local_now = now.astimezone(tz)
    for offset in range(0, 9):
        day = local_now + timedelta(days=offset)
        candidate = datetime.combine(day.date(), at, tzinfo=tz)
        if candidate > local_now and (repeat == "none" or _day_allowed(candidate, repeat)):
            return candidate
    raise ScheduleError("no matching day found")


def parse_hhmm(text: str) -> time:
    """Parse "HH:MM" or "HH:MM:SS"."""
    try:
        parts = [int(p) for p in text.strip().split(":")]
        return time(parts[0], parts[1], parts[2] if len(parts) > 2 else 0)
    except (ValueError, IndexError) as ex:
        raise ScheduleError(f"invalid time: {text!r}") from ex


def plan(
    *,
    now: datetime,
    tz: tzinfo,
    action: str,
    in_minutes: float | None = None,
    at: str | None = None,
    repeat: str = "none",
) -> tuple[datetime, str | None]:
    """Work out when a new job runs.

    Returns (UTC run time, local "HH:MM" for repeating jobs).
    `in_minutes` is a countdown timer; `at` is a clock time ("HH:MM") or a full
    ISO date-time. Exactly one of them is required.
    """
    if action not in ACTIONS:
        raise ScheduleError(f"unsupported action: {action}")
    if repeat not in REPEATS:
        raise ScheduleError(f"invalid repeat: {repeat}")
    if (in_minutes is None) == (at is None):
        raise ScheduleError("give either in_minutes or at")

    if in_minutes is not None:
        if repeat != "none":
            raise ScheduleError("a countdown timer can't repeat")
        if not 0 < in_minutes <= MAX_DELAY_MINUTES:
            raise ScheduleError("in_minutes must be between 1 second and 7 days")
        return now + timedelta(minutes=in_minutes), None

    assert at is not None
    text = at.strip()
    if "T" in text or " " in text or "-" in text:
        # Full date-time (naive means home time zone).
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError as ex:
            raise ScheduleError(f"invalid date-time: {at!r}") from ex
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=tz)
        if repeat != "none":
            local = parsed.astimezone(tz)
            run = next_occurrence(now, local.timetz().replace(tzinfo=None), repeat, tz)
            return run, f"{local:%H:%M}"
        if parsed <= now:
            raise ScheduleError("that time has already passed")
        if parsed - now > timedelta(minutes=MAX_DELAY_MINUTES):
            raise ScheduleError("can't schedule more than 7 days ahead")
        return parsed, None

    clock = parse_hhmm(text)
    run = next_occurrence(now, clock, repeat, tz)
    return run, (f"{clock:%H:%M}" if repeat != "none" else None)


def reschedule(job: Job, now: datetime, tz: tzinfo) -> Job | None:
    """Return the job's next run after it fired, or None for one-off jobs."""
    if job.repeat == "none" or not job.local_time:
        return None
    job.run_at = next_occurrence(now, parse_hhmm(job.local_time), job.repeat, tz)
    return job
