"""Volvo Plus sensors."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfEnergy,
    UnitOfEnergyDistance,
    UnitOfLength,
    UnitOfPower,
    UnitOfSpeed,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import DAILY_REQUEST_LIMIT, ApiLocation, ApiValue
from .const import (
    API_NONE_VALUE,
    CONF_MAX_TEMP_ENGINE,
    CONF_MAX_TEMP_HEAT,
    CONF_OUTDOOR,
    DATA_BATTERY_CAPACITY,
)
from .coordinator import VolvoBaseCoordinator, VolvoConfigEntry
from .scheduler import signal as schedule_signal
from .entity import (
    VolvoBaseEntity,
    VolvoEntity,
    VolvoEntityDescription,
    value_to_translation_key,
)

PARALLEL_UPDATES = 0
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class VolvoSensorDescription(VolvoEntityDescription, SensorEntityDescription):
    """Describes a Volvo sensor."""

    value_fn: Callable[[Any], Any] | None = None


def _availability(field: ApiValue) -> str:
    reason = field.extra.get("unavailableReason")
    return str(reason) if reason else str(field.value)


def _time_to_service_days(field: ApiValue) -> int:
    try:
        value = int(field.value)
    except (TypeError, ValueError):
        return 0
    return value * 30 if field.unit == "months" else value


def _charging_power(field: ApiValue) -> int:
    return field.value if isinstance(field.value, int) else 0


def _heading(field: ApiLocation) -> float | None:
    return field.heading if isinstance(field, ApiLocation) else None


_CHARGING_POWER_STATUS = [
    "fault",
    "initialization",
    "power_available_but_not_activated",
    "providing_power",
    "no_power_available",
]

_DESCRIPTIONS: tuple[VolvoSensorDescription, ...] = (
    # command-accessibility
    VolvoSensorDescription(
        key="availability",
        api_field="availabilityStatus",
        device_class=SensorDeviceClass.ENUM,
        options=[
            "available",
            "car_in_use",
            "no_internet",
            "ota_installation_in_progress",
            "power_saving_mode",
        ],
        value_fn=_availability,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # statistics
    VolvoSensorDescription(
        key="average_energy_consumption",
        api_field="averageEnergyConsumption",
        native_unit_of_measurement=UnitOfEnergyDistance.KILO_WATT_HOUR_PER_100_KM,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    VolvoSensorDescription(
        key="average_energy_consumption_automatic",
        api_field="averageEnergyConsumptionAutomatic",
        native_unit_of_measurement=UnitOfEnergyDistance.KILO_WATT_HOUR_PER_100_KM,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    VolvoSensorDescription(
        key="average_energy_consumption_charge",
        api_field="averageEnergyConsumptionSinceCharge",
        native_unit_of_measurement=UnitOfEnergyDistance.KILO_WATT_HOUR_PER_100_KM,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    VolvoSensorDescription(
        key="average_fuel_consumption",
        api_field="averageFuelConsumption",
        native_unit_of_measurement="L/100 km",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    VolvoSensorDescription(
        key="average_fuel_consumption_automatic",
        api_field="averageFuelConsumptionAutomatic",
        native_unit_of_measurement="L/100 km",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    VolvoSensorDescription(
        key="average_speed",
        api_field="averageSpeed",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    VolvoSensorDescription(
        key="average_speed_automatic",
        api_field="averageSpeedAutomatic",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    # vehicle details (static)
    VolvoSensorDescription(
        key="battery_capacity",
        api_field=DATA_BATTERY_CAPACITY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # fuel / energy state
    VolvoSensorDescription(
        key="battery_charge_level",
        api_field="batteryChargeLevel",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    # energy state
    VolvoSensorDescription(
        key="charger_connection_status",
        api_field="chargerConnectionStatus",
        device_class=SensorDeviceClass.ENUM,
        options=["connected", "disconnected", "fault"],
    ),
    VolvoSensorDescription(
        key="charging_current_limit",
        api_field="chargingCurrentLimit",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
    ),
    VolvoSensorDescription(
        key="charging_power",
        api_field="chargingPower",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=_charging_power,
    ),
    VolvoSensorDescription(
        key="charging_power_status",
        api_field="chargerPowerStatus",
        device_class=SensorDeviceClass.ENUM,
        options=_CHARGING_POWER_STATUS,
    ),
    VolvoSensorDescription(
        key="charging_status",
        api_field="chargingStatus",
        device_class=SensorDeviceClass.ENUM,
        options=["charging", "discharging", "done", "error", "idle", "scheduled"],
    ),
    VolvoSensorDescription(
        key="charging_type",
        api_field="chargingType",
        device_class=SensorDeviceClass.ENUM,
        options=["ac", "dc", "none"],
    ),
    # location
    VolvoSensorDescription(
        key="direction",
        api_field="location",
        native_unit_of_measurement=DEGREE,
        suggested_display_precision=0,
        value_fn=_heading,
    ),
    # statistics. The official app shows distanceToEmptyBattery, which can differ
    # from the energy state's electricRange (see below), so it is the main one.
    VolvoSensorDescription(
        key="distance_to_empty_battery",
        api_field="distanceToEmptyBattery",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    VolvoSensorDescription(
        key="distance_to_empty_tank",
        api_field="distanceToEmptyTank",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    # diagnostics
    VolvoSensorDescription(
        key="distance_to_service",
        api_field="distanceToService",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    VolvoSensorDescription(
        key="engine_time_to_service",
        api_field="engineHoursToService",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    # energy state: the range the energy API itself reports, off by default
    VolvoSensorDescription(
        key="electric_range",
        api_field="electricRange",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
    ),
    VolvoSensorDescription(
        key="estimated_charging_time",
        api_field="estimatedChargingTimeToTargetBatteryChargeLevel",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    # fuel
    VolvoSensorDescription(
        key="fuel_amount",
        api_field="fuelAmount",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    # odometer
    VolvoSensorDescription(
        key="odometer",
        api_field="odometer",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    ),
    # diagnostics
    VolvoSensorDescription(
        key="service_warning",
        api_field="serviceWarning",
        device_class=SensorDeviceClass.ENUM,
        options=[
            "distance_driven_almost_time_for_service",
            "distance_driven_overdue_for_service",
            "distance_driven_time_for_service",
            "engine_hours_almost_time_for_service",
            "engine_hours_overdue_for_service",
            "engine_hours_time_for_service",
            "no_warning",
            "regular_maintenance_almost_time_for_service",
            "regular_maintenance_overdue_for_service",
            "regular_maintenance_time_for_service",
            "unknown_warning",
        ],
    ),
    VolvoSensorDescription(
        key="target_battery_charge_level",
        api_field="targetBatteryChargeLevel",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
    ),
    VolvoSensorDescription(
        key="time_to_service",
        api_field="timeToService",
        native_unit_of_measurement=UnitOfTime.DAYS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_time_to_service_days,
    ),
    VolvoSensorDescription(
        key="trip_meter_automatic",
        api_field="tripMeterAutomatic",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
    ),
    VolvoSensorDescription(
        key="trip_meter_manual",
        api_field="tripMeterManual",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    runtime = entry.runtime_data
    entities: dict[str, SensorEntity] = {}

    for coordinator in runtime.interval_coordinators:
        for description in _DESCRIPTIONS:
            if description.key in entities:
                continue
            if description.api_field in coordinator.data:
                entities[description.key] = VolvoSensor(coordinator, description)

    entities["api_requests"] = VolvoRequestsSensor(entry)
    entities["next_scheduled_action"] = VolvoNextScheduleSensor(entry)
    async_add_entities(entities.values())


class VolvoSensor(VolvoEntity, SensorEntity):
    """A value reported by the car."""

    entity_description: VolvoSensorDescription

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        if api_field is None:
            self._attr_native_value = None
            return

        desc = self.entity_description
        if desc.value_fn:
            value = desc.value_fn(api_field)
        elif isinstance(api_field, ApiValue):
            value = api_field.value
        else:
            value = None

        if desc.device_class == SensorDeviceClass.ENUM and value is not None:
            text = str(value)
            if text.upper() == API_NONE_VALUE:
                value = None
            else:
                key = value_to_translation_key(text)
                if desc.options and key not in desc.options:
                    # Volvo added a value we don't know. Home Assistant would
                    # reject it for an enum sensor, so show unknown and log it.
                    _LOGGER.warning(
                        "Unknown value '%s' for %s. Please report it at the "
                        "Volvo Plus issue tracker",
                        text,
                        desc.key,
                    )
                    value = None
                else:
                    value = key

        self._attr_native_value = value


class VolvoRequestsSensor(CoordinatorEntity[VolvoBaseCoordinator], VolvoBaseEntity, SensorEntity):
    """How many API requests this integration made today (UTC)."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = "requests"
    _attr_suggested_display_precision = 0

    def __init__(self, entry: VolvoConfigEntry) -> None:
        """Initialize."""
        CoordinatorEntity.__init__(self, entry.runtime_data.fast_coordinator)
        VolvoBaseEntity.__init__(
            self, entry, VolvoSensorDescription(key="api_requests")
        )
        self._counter = entry.runtime_data.context.counter

    @property
    def native_value(self) -> int:
        """Return today's request count."""
        return self._counter.total_today

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the limit and a per-endpoint breakdown."""
        total = self._counter.total_today
        return {
            "daily_limit": DAILY_REQUEST_LIMIT,
            "remaining": max(DAILY_REQUEST_LIMIT - total, 0),
            "day_utc": self._counter.day,
            "by_endpoint": dict(self._counter.by_operation),
        }


class VolvoNextScheduleSensor(VolvoBaseEntity, SensorEntity):
    """When the next scheduled heater/engine/lock action runs (and the full list)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, entry: VolvoConfigEntry) -> None:
        """Initialize."""
        super().__init__(entry, VolvoSensorDescription(key="next_scheduled_action"))

    async def async_added_to_hass(self) -> None:
        """Update whenever the schedule changes."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                schedule_signal(self.entry.entry_id),
                self.async_write_ha_state,
            )
        )

    @property
    def native_value(self):
        """Return the time of the soonest job."""
        jobs = self.entry.runtime_data.scheduler.jobs
        return jobs[0].run_at if jobs else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return all jobs."""
        return {
            "jobs": [j.as_dict() for j in self.entry.runtime_data.scheduler.jobs],
            "outdoor_entity": self.entry.options.get(CONF_OUTDOOR) or None,
            "lead_table_climatization": self.entry.runtime_data.scheduler.lead_table("climatization-start"),
            "lead_table_engine": self.entry.runtime_data.scheduler.lead_table("engine-start"),
            "max_temp_climatization": self.entry.options.get(CONF_MAX_TEMP_HEAT),
            "max_temp_engine": self.entry.options.get(CONF_MAX_TEMP_ENGINE),
        }
