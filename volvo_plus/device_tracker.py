"""Volvo Plus device tracker."""

from homeassistant.components.device_tracker import TrackerEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import ApiLocation, ApiValue
from .coordinator import VolvoConfigEntry
from .entity import VolvoEntity, VolvoEntityDescription

PARALLEL_UPDATES = 0

_DESCRIPTION = VolvoEntityDescription(key="location", api_field="location")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the tracker if the car reports a location."""
    coordinator = entry.runtime_data.slow_coordinator
    if _DESCRIPTION.api_field in coordinator.data:
        async_add_entities([VolvoDeviceTracker(coordinator, _DESCRIPTION)])


class VolvoDeviceTracker(VolvoEntity, TrackerEntity):
    """Where the car was last seen."""

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        if not isinstance(api_field, ApiLocation):
            return
        self._attr_latitude = api_field.latitude
        self._attr_longitude = api_field.longitude
        attrs: dict[str, float | None] = {}
        if api_field.heading is not None:
            attrs["heading"] = api_field.heading
        if api_field.altitude is not None:
            attrs["altitude"] = api_field.altitude
        self._extra_attrs = attrs
