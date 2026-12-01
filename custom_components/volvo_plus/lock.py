"""Volvo Plus lock."""

import logging
from typing import Any

from homeassistant.components.lock import LockEntity, LockEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import ApiLocation, ApiValue, VolvoApiError
from .const import DOMAIN
from .coordinator import (
    VolvoConfigEntry,
    schedule_location_update,
    schedule_post_command_refresh,
)
from .entity import VolvoEntity, VolvoEntityDescription

PARALLEL_UPDATES = 1
_LOGGER = logging.getLogger(__name__)

_DESCRIPTION = VolvoEntityDescription(key="lock", api_field="centralLock")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the lock."""
    runtime = entry.runtime_data
    if "LOCK" not in runtime.context.supported_commands:
        return
    coordinator = runtime.fast_coordinator
    if _DESCRIPTION.api_field in coordinator.data:
        async_add_entities([VolvoLock(coordinator, _DESCRIPTION)])


class VolvoLock(VolvoEntity, LockEntity):
    """The car's central lock."""

    entity_description: LockEntityDescription

    async def async_lock(self, **kwargs: Any) -> None:
        """Lock the car."""
        await self._async_command("lock", locked=True)

    async def async_unlock(self, **kwargs: Any) -> None:
        """Unlock the car."""
        await self._async_command("unlock", locked=False)

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        if not isinstance(api_field, ApiValue):
            self._attr_is_locked = None
            return
        self._attr_is_locked = api_field.value == "LOCKED"

    async def _async_command(self, command: str, *, locked: bool) -> None:
        if locked:
            self._attr_is_locking = True
        else:
            self._attr_is_unlocking = True
        self.async_write_ha_state()

        try:
            result = await self.coordinator.context.api.async_execute_command(command)
        except VolvoApiError as ex:
            self._reset_progress()
            raise self._error(command, str(ex.status or ""), ex.message) from ex

        if not result.ok:
            self._reset_progress()
            raise self._error(command, result.invoke_status, result.message)

        self._reset_progress()
        # Show the new state right away; the follow-up refresh confirms it.
        field = self.coordinator.get_api_field("centralLock")
        if isinstance(field, ApiValue):
            field.value = "LOCKED" if locked else "UNLOCKED"
        self._attr_is_locked = locked
        self.async_write_ha_state()

        if locked:
            schedule_location_update(self.coordinator)
        schedule_post_command_refresh(self.coordinator.config_entry)

    def _reset_progress(self) -> None:
        self._attr_is_locking = False
        self._attr_is_unlocking = False
        self.async_write_ha_state()

    @staticmethod
    def _error(command: str, status: str, message: str) -> HomeAssistantError:
        return HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="command_failure",
            translation_placeholders={
                "command": command,
                "status": status,
                "message": message,
            },
        )
