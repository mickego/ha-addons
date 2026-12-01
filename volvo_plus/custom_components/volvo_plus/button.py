"""Volvo Plus buttons."""

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import VolvoApiError
from .const import DOMAIN
from .coordinator import VolvoConfigEntry, schedule_post_command_refresh
from .entity import VolvoBaseEntity, VolvoEntityDescription

PARALLEL_UPDATES = 1
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class VolvoButtonDescription(VolvoEntityDescription, ButtonEntityDescription):
    """Describes a Volvo command button."""

    api_command: str
    required_command_key: str
    data: dict[str, Any] | None = None


_DESCRIPTIONS: tuple[VolvoButtonDescription, ...] = (
    VolvoButtonDescription(
        key="climatization_start",
        api_command="climatization-start",
        required_command_key="CLIMATIZATION_START",
    ),
    VolvoButtonDescription(
        key="climatization_stop",
        api_command="climatization-stop",
        required_command_key="CLIMATIZATION_STOP",
    ),
    VolvoButtonDescription(
        key="engine_start",
        api_command="engine-start",
        required_command_key="ENGINE_START",
        data={"runtimeMinutes": 15},
    ),
    VolvoButtonDescription(
        key="engine_stop",
        api_command="engine-stop",
        required_command_key="ENGINE_STOP",
    ),
    VolvoButtonDescription(
        key="flash", api_command="flash", required_command_key="FLASH"
    ),
    VolvoButtonDescription(
        key="honk", api_command="honk", required_command_key="HONK"
    ),
    VolvoButtonDescription(
        key="honk_flash",
        api_command="honk-flash",
        required_command_key="HONK_AND_FLASH",
    ),
    VolvoButtonDescription(
        key="lock_reduced_guard",
        api_command="lock-reduced-guard",
        required_command_key="LOCK_REDUCED_GUARD",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up buttons."""
    supported = entry.runtime_data.context.supported_commands
    entities: list[ButtonEntity] = [
        VolvoButton(entry, description)
        for description in _DESCRIPTIONS
        if description.required_command_key in supported
    ]
    entities.append(VolvoRefreshButton(entry))
    async_add_entities(entities)


class VolvoButton(VolvoBaseEntity, ButtonEntity):
    """Sends a command to the car."""

    entity_description: VolvoButtonDescription

    async def async_press(self) -> None:
        """Send the command."""
        command = self.entity_description.api_command
        api = self.entry.runtime_data.context.api
        _LOGGER.debug("Command %s executing", command)

        try:
            result = await api.async_execute_command(command, self.entity_description.data)
        except VolvoApiError as ex:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failure",
                translation_placeholders={
                    "command": command,
                    "status": str(ex.status or ""),
                    "message": ex.message,
                },
            ) from ex

        if not result.ok:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failure",
                translation_placeholders={
                    "command": command,
                    "status": result.invoke_status,
                    "message": result.message,
                },
            )

        schedule_post_command_refresh(self.entry)


class VolvoRefreshButton(VolvoBaseEntity, ButtonEntity):
    """Refreshes all data now (uses about a dozen requests)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: VolvoConfigEntry) -> None:
        """Initialize."""
        super().__init__(entry, VolvoEntityDescription(key="refresh"))

    async def async_press(self) -> None:
        """Refresh every coordinator."""
        for coordinator in self.entry.runtime_data.interval_coordinators:
            await coordinator.async_request_refresh()
