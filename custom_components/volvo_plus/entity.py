"""Base entities."""

from abc import abstractmethod
from dataclasses import dataclass
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import ApiLocation, ApiValue
from .const import DOMAIN, MANUFACTURER
from .coordinator import VolvoBaseCoordinator, VolvoConfigEntry


def get_unique_id(vin: str, key: str) -> str:
    """Return the unique ID of an entity."""
    return f"{vin}_{key}".lower()


def value_to_translation_key(value: str) -> str:
    """Make an API value usable as a translation key."""
    return value.lower()


def device_info_for(entry: VolvoConfigEntry) -> DeviceInfo:
    """Return the shared device info of the vehicle."""
    vehicle = entry.runtime_data.context.vehicle
    year = f" ({vehicle.model_year})" if vehicle.model_year else ""
    model = (
        f"{vehicle.model}{year}"
        if vehicle.fuel_type == "NONE"
        else f"{vehicle.model} {vehicle.fuel_type}{year}"
    )
    return DeviceInfo(
        identifiers={(DOMAIN, vehicle.vin)},
        manufacturer=MANUFACTURER,
        model=model,
        model_id=f"{vehicle.model}{year}",
        name=f"{MANUFACTURER} {vehicle.model}",
        serial_number=vehicle.vin,
    )


@dataclass(frozen=True, kw_only=True)
class VolvoEntityDescription(EntityDescription):
    """Describes a Volvo entity."""

    api_field: str | None = None


class VolvoBaseEntity(Entity):
    """Entity that belongs to the vehicle device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, entry: VolvoConfigEntry, description: VolvoEntityDescription
    ) -> None:
        """Initialize."""
        self.entity_description = description
        self.entry = entry
        self._attr_translation_key = description.key
        self._attr_unique_id = get_unique_id(
            entry.runtime_data.context.vehicle.vin, description.key
        )
        self._attr_device_info = device_info_for(entry)


class VolvoEntity(CoordinatorEntity[VolvoBaseCoordinator], VolvoBaseEntity):
    """Entity fed by a coordinator."""

    def __init__(
        self, coordinator: VolvoBaseCoordinator, description: VolvoEntityDescription
    ) -> None:
        """Initialize."""
        CoordinatorEntity.__init__(self, coordinator)
        VolvoBaseEntity.__init__(self, coordinator.config_entry, description)
        self._extra_attrs: dict[str, Any] = {}
        self._car_timestamp: str | None = None
        self._refresh_from(coordinator.get_api_field(description.api_field))

    def _refresh_from(self, api_field: Any) -> None:
        timestamp = getattr(api_field, "timestamp", None)
        self._car_timestamp = timestamp.isoformat() if timestamp else None
        self._update_state(api_field)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle new data."""
        self._refresh_from(
            self.coordinator.get_api_field(self.entity_description.api_field)
        )
        super()._handle_coordinator_update()

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return when the car itself reported this value, plus extras."""
        attrs = dict(self._extra_attrs)
        if self._car_timestamp:
            attrs["reported_by_car"] = self._car_timestamp
        return attrs or None

    @property
    def available(self) -> bool:
        """Return True if the API currently provides this field."""
        if self.entity_description.api_field:
            field = self.coordinator.get_api_field(self.entity_description.api_field)
            return super().available and field is not None
        return super().available

    @abstractmethod
    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        """Update the entity state from the API field."""
