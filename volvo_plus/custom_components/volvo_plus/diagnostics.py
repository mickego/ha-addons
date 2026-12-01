"""Diagnostics for Volvo Plus."""

from dataclasses import asdict
from typing import Any

from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers.redact import async_redact_data

from .const import CONF_VIN
from .coordinator import VolvoConfigEntry

_TO_REDACT_ENTRY = [
    CONF_ACCESS_TOKEN,
    CONF_API_KEY,
    CONF_VIN,
    "id_token",
    "refresh_token",
]
_TO_REDACT_DATA = ["latitude", "longitude", "altitude", "heading", "vin"]


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: VolvoConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    runtime = entry.runtime_data
    out: dict[str, Any] = {
        "entry_data": async_redact_data(entry.data, _TO_REDACT_ENTRY),
        "options": dict(entry.options),
        "vehicle": async_redact_data(asdict(runtime.context.vehicle), _TO_REDACT_DATA),
        "supported_commands": runtime.context.supported_commands,
        "requests_today": runtime.context.counter.as_dict(),
    }
    for coordinator in runtime.interval_coordinators:
        out[coordinator.name] = {
            "update_interval": str(coordinator.update_interval),
            "data": {
                key: async_redact_data(asdict(value), _TO_REDACT_DATA)
                for key, value in (coordinator.data or {}).items()
            },
        }
    return out
