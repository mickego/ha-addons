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
MAX_LEAD_MINUTES = 360
AUTO_MAX_LEAD = 120  # the automatic lead time never exceeds this
AUTO_FALLBACK_LEAD = 25  # used when the outdoor temperature is unknown

# "T:M" = at T deg C or colder, start M minutes before ready (coldest limit wins).
DEFAULT_LEAD_TABLE_TEXT = "-20:60, -15:50, -10:40, -5:30, 0:25, 5:20, 10:15, 15:10"


class ScheduleError(ValueError):
    """The requested schedule is invalid."""


def parse_lead_table(text: str | None) -> list[tuple[float, float]]:
    """Parse "-10:40, 0:25, 10:15" into [(temp, minutes)] sorted coldest first.

    Raises ScheduleError for anything that isn't `temperature:minutes`.
    """
    pairs: dict[float, float] = {}
    for part in (text or DEFAULT_LEAD_TABLE_TEXT).replace(";", ",").replace("\n", ",").split(","):
        part = part.strip()
        if not part:
            continue
        temp_text, sep, minutes_text = part.partition(":")
        try:
            if not sep:
                raise ValueError
            temp, minutes = float(temp_text.replace(",", ".")), float(minutes_text)
        except ValueError as ex:
            raise ScheduleError(f"invalid entry: {part!r}") from ex
        if not -60 <= temp <= 60 or not 1 <= minutes <= AUTO_MAX_LEAD:
            raise ScheduleError(f"out of range: {part!r}")
        pairs[temp] = minutes
    if not pairs:
        raise ScheduleError("the table is empty")
    return sorted(pairs.items())


def auto_lead_minutes(
    temp_c: float | None,
    fallback: float = AUTO_FALLBACK_LEAD,
    table: list[tuple[float, float]] | None = None,
) -> float:
    """How many minutes before "ready" to start, from the outdoor temperature.

    Uses the first (coldest-first) entry whose temperature is at or above the
    outdoor temperature; warmer than every entry uses the warmest entry.
    """
    if temp_c is None:
        return fallback
    table = table or parse_lead_table(None)
    for limit, minutes in table:
        if temp_c <= limit:
            return minutes
    return table[-1][1]


@dataclass(slots=True)
class Job:
    """One scheduled action."""

    id: str
    action: str
    run_at: datetime  # timezone-aware, UTC
    repeat: str = "none"
    local_time: str | None = None  # "HH:MM" (the READY time) in the home time zone, for repeats
    lead: float = 0  # minutes the job runs before the wanted ready time
    auto: bool = False  # lead time is decided from the outdoor temperature when it is due
    ready: datetime | None = None  # wanted ready time (UTC), set for auto jobs

    def as_dict(self) -> dict:
        """Serialize."""
        return {
            "id": self.id,
            "action": self.action,
            "run_at": self.run_at.isoformat(),
            "repeat": self.repeat,
            "local_time": self.local_time,
            "lead": self.lead,
            "auto": self.auto,
            "ready_at": (self.ready or self.run_at + timedelta(minutes=self.lead)).isoformat(),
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
            lead=float(raw.get("lead", 0) or 0),
            auto=bool(raw.get("auto", False)),
            ready=datetime.fromisoformat(raw["ready_at"]) if raw.get("auto") and raw.get("ready_at") else None,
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
    lead_minutes: float = 0,
) -> tuple[datetime, str | None]:
    """Work out when a new job runs.

    Returns (UTC run time, local "HH:MM" for repeating jobs).
    `in_minutes` is a countdown timer; `at` is a clock time ("HH:MM") or a full
    ISO date-time. Exactly one of them is required.

    With `lead_minutes`, `at` is the time the car should be *ready*: the job
    runs that many minutes earlier (e.g. ready 06:45, lead 20 -> starts 06:25).
    """
    if action not in ACTIONS:
        raise ScheduleError(f"unsupported action: {action}")
    if repeat not in REPEATS:
        raise ScheduleError(f"invalid repeat: {repeat}")
    if (in_minutes is None) == (at is None):
        raise ScheduleError("give either in_minutes or at")
    if not 0 <= lead_minutes <= MAX_LEAD_MINUTES:
        raise ScheduleError("lead_minutes must be between 0 and 360")
    if lead_minutes and in_minutes is not None:
        raise ScheduleError("lead_minutes only works with a clock time")
    lead = timedelta(minutes=lead_minutes)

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
            ready = next_occurrence(now + lead, local.timetz().replace(tzinfo=None), repeat, tz)
            return ready - lead, f"{local:%H:%M}"
        if parsed - lead <= now:
            raise ScheduleError("that time has already passed")
        if parsed - now > timedelta(minutes=MAX_DELAY_MINUTES):
            raise ScheduleError("can't schedule more than 7 days ahead")
        return parsed - lead, None

    clock = parse_hhmm(text)
    ready = next_occurrence(now + lead, clock, repeat, tz)
    return ready - lead, (f"{clock:%H:%M}" if repeat != "none" else None)


def too_warm(temp_c: float | None, limit: float | None) -> bool:
    """True if the outdoor temperature is above the "no start above" limit."""
    return temp_c is not None and limit is not None and temp_c > limit


def plan_auto(
    *, now: datetime, tz: tzinfo, action: str, at: str, repeat: str = "none"
) -> tuple[datetime, datetime, str | None]:
    """Plan a job whose lead time is decided later from the outdoor temperature.

    Returns (check time, ready time, local "HH:MM" for repeats). The job first
    wakes up AUTO_MAX_LEAD minutes before ready (or now, if that has passed),
    reads the temperature and then starts at the right moment.
    """
    ready, local = plan(now=now, tz=tz, action=action, at=at, repeat=repeat)
    return max(now, ready - timedelta(minutes=AUTO_MAX_LEAD)), ready, local


def reschedule(job: Job, now: datetime, tz: tzinfo) -> Job | None:
    """Return the job's next run after it fired, or None for one-off jobs."""
    if job.repeat == "none" or not job.local_time:
        return None
    if job.auto:
        wait = timedelta(minutes=AUTO_MAX_LEAD)
        job.ready = next_occurrence(now + wait, parse_hhmm(job.local_time), job.repeat, tz)
        job.run_at = job.ready - wait
        return job
    lead = timedelta(minutes=job.lead)
    job.run_at = next_occurrence(now + lead, parse_hhmm(job.local_time), job.repeat, tz) - lead
    return job
