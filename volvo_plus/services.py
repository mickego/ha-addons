"""Volvo Plus services."""

import re
from typing import Any

try:  # Home Assistant moved from voluptuous to probatio (same API)
    import probatio as vol
except ImportError:  # pragma: no cover - older Home Assistant
    import voluptuous as vol  # type: ignore[no-redef]

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, service

from .api import VolvoApiError
from .const import DOMAIN
from .coordinator import VolvoConfigEntry, schedule_post_command_refresh
from .schedule_logic import REPEATS, ScheduleError

SERVICE_EXECUTE_COMMAND = "execute_command"
SERVICE_REFRESH = "refresh"
SERVICE_SCHEDULE = "schedule_action"
SERVICE_CANCEL_SCHEDULE = "cancel_schedule"

# Commands are used in a URL path, so only allow what Volvo's command names use.
_COMMAND_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# `entry` or `device_id` pick the car; with a single car neither is needed.
_TARGET = {vol.Optional("entry"): str, vol.Optional("device_id"): str}

EXECUTE_COMMAND_SCHEMA = vol.Schema(
    {**_TARGET, vol.Required("command"): str, vol.Optional("data"): dict}
)
REFRESH_SCHEMA = vol.Schema({**_TARGET})
SCHEDULE_SCHEMA = vol.Schema(
    {
        **_TARGET,
        vol.Required("action"): str,
        vol.Optional("in_minutes"): vol.Coerce(float),
        vol.Optional("at"): str,
        vol.Optional("repeat", default="none"): vol.In(REPEATS),
        vol.Optional("lead_minutes", default=0): vol.Coerce(float),
        vol.Optional("auto_lead", default=False): bool,
    }
)
CANCEL_SCHEMA = vol.Schema({**_TARGET, vol.Optional("job_id"): str})


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register services."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_EXECUTE_COMMAND,
        _execute_command,
        schema=EXECUTE_COMMAND_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _refresh, schema=REFRESH_SCHEMA)
    hass.services.async_register(
        DOMAIN,
        SERVICE_SCHEDULE,
        _schedule,
        schema=SCHEDULE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_SCHEDULE, _cancel, schema=CANCEL_SCHEMA
    )


def _get_entry(call: ServiceCall) -> VolvoConfigEntry:
    """Find the car: by entry id, by device, or the only loaded one."""
    hass = call.hass
    if entry_id := call.data.get("entry"):
        return service.async_get_config_entry(hass, DOMAIN, entry_id)

    if device_id := call.data.get("device_id"):
        device = dr.async_get(hass).async_get(device_id)
        for entry_id in device.config_entries if device else ():
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry and entry.domain == DOMAIN:
                return service.async_get_config_entry(hass, DOMAIN, entry.entry_id)

    loaded = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED
    ]
    if len(loaded) == 1:
        return loaded[0]
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="entry_required"
    )


def _command_failure(command: str, status: str, message: str) -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="command_failure",
        translation_placeholders={"command": command, "status": status, "message": message},
    )


async def _execute_command(call: ServiceCall) -> dict[str, Any]:
    """Send any command the car supports, e.g. `climatization-start`."""
    entry = _get_entry(call)
    command = call.data["command"].strip().lower().replace("_", "-")
    if not _COMMAND_RE.match(command):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_command",
            translation_placeholders={"command": call.data["command"]},
        )

    api = entry.runtime_data.context.api
    try:
        result = await api.async_execute_command(command, call.data.get("data"))
    except VolvoApiError as ex:
        raise _command_failure(command, str(ex.status or ""), ex.message) from ex

    if not result.ok:
        raise _command_failure(command, result.invoke_status, result.message)

    schedule_post_command_refresh(entry)
    return {"command": command, "status": result.invoke_status, "message": result.message}


async def _refresh(call: ServiceCall) -> None:
    """Refresh all data now."""
    entry = _get_entry(call)
    for coordinator in entry.runtime_data.interval_coordinators:
        await coordinator.async_request_refresh()


async def _schedule(call: ServiceCall) -> dict[str, Any]:
    """Run a heater/engine/lock action at a time or after a countdown."""
    entry = _get_entry(call)
    try:
        job = await entry.runtime_data.scheduler.async_add(
            call.data["action"],
            in_minutes=call.data.get("in_minutes"),
            at=call.data.get("at"),
            repeat=call.data.get("repeat", "none"),
            lead_minutes=call.data.get("lead_minutes", 0),
            auto_lead=call.data.get("auto_lead", False),
        )
    except ScheduleError as ex:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_schedule",
            translation_placeholders={"message": str(ex)},
        ) from ex
    return job.as_dict()


async def _cancel(call: ServiceCall) -> None:
    """Cancel one scheduled action, or all of them."""
    entry = _get_entry(call)
    await entry.runtime_data.scheduler.async_cancel(call.data.get("job_id"))
