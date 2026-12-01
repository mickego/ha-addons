"""Warn when the car has been left unlocked or with something open."""

from collections.abc import Callable
from datetime import datetime
import logging

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later

from .api import ApiValue
from .const import CONF_OPEN_ALERT_MIN, DEFAULT_OPEN_ALERT_MIN, EVENT_UNSECURED
from .coordinator import VolvoConfigEntry
from .notifier import _is_sv, async_notify

_LOGGER = logging.getLogger(__name__)

_OPEN_VALUES = ("OPEN", "AJAR")
# API field -> (Swedish, English)
_FIELDS = {
    "frontLeftDoor": ("Dörr vänster fram", "Front left door"),
    "frontRightDoor": ("Dörr höger fram", "Front right door"),
    "rearLeftDoor": ("Dörr vänster bak", "Rear left door"),
    "rearRightDoor": ("Dörr höger bak", "Rear right door"),
    "hood": ("Motorhuv", "Hood"),
    "tailgate": ("Baklucka", "Tailgate"),
    "frontLeftWindow": ("Fönster vänster fram", "Front left window"),
    "frontRightWindow": ("Fönster höger fram", "Front right window"),
    "rearLeftWindow": ("Fönster vänster bak", "Rear left window"),
    "rearRightWindow": ("Fönster höger bak", "Rear right window"),
    "sunroof": ("Soltak", "Sunroof"),
}


def unsecured_reasons(data: dict | None) -> list[str]:
    """Return what is unsecured: "unlocked" and/or API field names. Empty if the car is in use."""
    data = data or {}
    engine = data.get("engineStatus")
    if isinstance(engine, ApiValue) and str(engine.value).upper() == "RUNNING":
        return []
    reasons: list[str] = []
    lock = data.get("centralLock")
    if isinstance(lock, ApiValue) and str(lock.value).upper() == "UNLOCKED":
        reasons.append("unlocked")
    for key in _FIELDS:
        field = data.get(key)
        if isinstance(field, ApiValue) and str(field.value).upper() in _OPEN_VALUES:
            reasons.append(key)
    return reasons


class VolvoSecurityWatcher:
    """Notify once per episode when the car stays unsecured for too long."""

    def __init__(self, hass: HomeAssistant, entry: VolvoConfigEntry) -> None:
        """Initialize."""
        self.hass = hass
        self.entry = entry
        self._unsub_listener: Callable[[], None] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._alerted = False
        self.minutes = int(entry.options.get(CONF_OPEN_ALERT_MIN, DEFAULT_OPEN_ALERT_MIN))

    @callback
    def async_start(self) -> None:
        """Start watching (does nothing when the limit is 0)."""
        if self.minutes <= 0:
            return
        fast = self.entry.runtime_data.fast_coordinator
        self._unsub_listener = fast.async_add_listener(self._on_update)
        self._on_update()

    @callback
    def async_stop(self) -> None:
        """Stop watching."""
        if self._unsub_listener:
            self._unsub_listener()
            self._unsub_listener = None
        self._cancel_timer()

    def _cancel_timer(self) -> None:
        if self._unsub_timer:
            self._unsub_timer()
            self._unsub_timer = None

    def _reasons(self) -> list[str]:
        return unsecured_reasons(self.entry.runtime_data.fast_coordinator.data)

    @callback
    def _on_update(self) -> None:
        if self._reasons():
            if self._unsub_timer is None and not self._alerted:
                self._unsub_timer = async_call_later(self.hass, self.minutes * 60, self._on_timer)
        else:
            self._cancel_timer()
            self._alerted = False

    async def _on_timer(self, _now: datetime) -> None:
        self._unsub_timer = None
        reasons = self._reasons()
        if not reasons or self._alerted:
            return
        self._alerted = True
        sv = _is_sv(self.hass)
        names = [
            (("Olåst", "Unlocked") if r == "unlocked" else _FIELDS[r])[0 if sv else 1]
            for r in reasons
        ]
        model = self.entry.runtime_data.context.vehicle.model
        message = (
            f"Bilen har stått i {self.minutes} min med: {', '.join(names)}."
            if sv
            else f"The car has been left for {self.minutes} min with: {', '.join(names)}."
        )
        self.hass.bus.async_fire(
            EVENT_UNSECURED,
            {"entry_id": self.entry.entry_id, "minutes": self.minutes, "reasons": reasons},
        )
        await async_notify(self.hass, self.entry, f"Volvo {model}", message)
