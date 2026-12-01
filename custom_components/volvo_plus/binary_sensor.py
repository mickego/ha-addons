"""Volvo Plus binary sensors."""

from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import ApiLocation, ApiValue
from homeassistant.components import persistent_notification

from .const import (
    API_NONE_VALUE,
    CONF_SERVICE_WARN_DAYS,
    CONF_SERVICE_WARN_KM,
    DEFAULT_SERVICE_WARN_DAYS,
    DEFAULT_SERVICE_WARN_KM,
    EVENT_SERVICE_SOON,
)
from .notifier import async_notify
from .sensor import _time_to_service_days
from .coordinator import VolvoConfigEntry
from .entity import VolvoEntity, VolvoEntityDescription

PARALLEL_UPDATES = 0

_OPEN = ("OPEN", "AJAR")
_TYRE_BAD = ("VERY_LOW_PRESSURE", "LOW_PRESSURE", "HIGH_PRESSURE")


@dataclass(frozen=True, kw_only=True)
class VolvoBinarySensorDescription(
    BinarySensorEntityDescription, VolvoEntityDescription
):
    """Describes a Volvo binary sensor."""

    on_values: tuple[str, ...]
    # For aggregate sensors: on if ANY of these API fields has an on-value.
    api_fields: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class _Door(VolvoBinarySensorDescription):
    device_class: BinarySensorDeviceClass = BinarySensorDeviceClass.DOOR
    on_values: tuple[str, ...] = field(default=_OPEN, init=False)


@dataclass(frozen=True, kw_only=True)
class _Window(VolvoBinarySensorDescription):
    device_class: BinarySensorDeviceClass = BinarySensorDeviceClass.WINDOW
    on_values: tuple[str, ...] = field(default=_OPEN, init=False)


@dataclass(frozen=True, kw_only=True)
class _Tyre(VolvoBinarySensorDescription):
    device_class: BinarySensorDeviceClass = BinarySensorDeviceClass.PROBLEM
    on_values: tuple[str, ...] = field(default=_TYRE_BAD, init=False)


def _warning(key: str, api_field: str, *, on=("FAILURE",), diagnostic=True):
    return VolvoBinarySensorDescription(
        key=key,
        api_field=api_field,
        device_class=BinarySensorDeviceClass.PROBLEM,
        on_values=on,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
    )


_DESCRIPTIONS: tuple[VolvoBinarySensorDescription, ...] = (
    # brakes
    _warning("brake_fluid_level_warning", "brakeFluidLevelWarning", on=("TOO_LOW",), diagnostic=False),
    # warnings (lights)
    _warning("brake_light_center_warning", "brakeLightCenterWarning"),
    _warning("brake_light_left_warning", "brakeLightLeftWarning"),
    _warning("brake_light_right_warning", "brakeLightRightWarning"),
    _warning("daytime_running_light_left_warning", "daytimeRunningLightLeftWarning"),
    _warning("daytime_running_light_right_warning", "daytimeRunningLightRightWarning"),
    _warning("fog_light_front_warning", "fogLightFrontWarning"),
    _warning("fog_light_rear_warning", "fogLightRearWarning"),
    _warning("hazard_lights_warning", "hazardLightsWarning"),
    _warning("high_beam_left_warning", "highBeamLeftWarning"),
    _warning("high_beam_right_warning", "highBeamRightWarning"),
    _warning("low_beam_left_warning", "lowBeamLeftWarning"),
    _warning("low_beam_right_warning", "lowBeamRightWarning"),
    _warning("position_light_front_left_warning", "positionLightFrontLeftWarning"),
    _warning("position_light_front_right_warning", "positionLightFrontRightWarning"),
    _warning("position_light_rear_left_warning", "positionLightRearLeftWarning"),
    _warning("position_light_rear_right_warning", "positionLightRearRightWarning"),
    _warning("registration_plate_light_warning", "registrationPlateLightWarning"),
    _warning("reverse_lights_warning", "reverseLightsWarning"),
    _warning("side_mark_lights_warning", "sideMarkLightsWarning"),
    _warning("turn_indication_front_left_warning", "turnIndicationFrontLeftWarning"),
    _warning("turn_indication_front_right_warning", "turnIndicationFrontRightWarning"),
    _warning("turn_indication_rear_left_warning", "turnIndicationRearLeftWarning"),
    _warning("turn_indication_rear_right_warning", "turnIndicationRearRightWarning"),
    # engine
    _warning("coolant_level_warning", "engineCoolantLevelWarning", on=("TOO_LOW",), diagnostic=False),
    _warning("oil_level_warning", "oilLevelWarning", on=("SERVICE_REQUIRED", "TOO_LOW", "TOO_HIGH"), diagnostic=False),
    # diagnostics
    _warning("washer_fluid_level_warning", "washerFluidLevelWarning", on=("TOO_LOW",), diagnostic=False),
    # engine-status
    VolvoBinarySensorDescription(
        key="engine_status",
        api_field="engineStatus",
        device_class=BinarySensorDeviceClass.RUNNING,
        on_values=("RUNNING",),
    ),
    # doors
    _Door(key="door_front_left", api_field="frontLeftDoor"),
    _Door(key="door_front_right", api_field="frontRightDoor"),
    _Door(key="door_rear_left", api_field="rearLeftDoor"),
    _Door(key="door_rear_right", api_field="rearRightDoor"),
    _Door(key="hood", api_field="hood"),
    _Door(key="tailgate", api_field="tailgate"),
    _Door(key="tank_lid", api_field="tankLid"),
    # windows
    _Window(key="sunroof", api_field="sunroof"),
    _Window(key="window_front_left", api_field="frontLeftWindow"),
    _Window(key="window_front_right", api_field="frontRightWindow"),
    _Window(key="window_rear_left", api_field="rearLeftWindow"),
    _Window(key="window_rear_right", api_field="rearRightWindow"),
    # tyres
    _Tyre(key="tire_front_left", api_field="frontLeft"),
    _Tyre(key="tire_front_right", api_field="frontRight"),
    _Tyre(key="tire_rear_left", api_field="rearLeft"),
    _Tyre(key="tire_rear_right", api_field="rearRight"),
    # NEW: charging state as proper binary sensors (handy in automations)
    VolvoBinarySensorDescription(
        key="charger_connected",
        api_field="chargerConnectionStatus",
        device_class=BinarySensorDeviceClass.PLUG,
        on_values=("CONNECTED",),
    ),
    VolvoBinarySensorDescription(
        key="charging_active",
        api_field="chargingStatus",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        on_values=("CHARGING",),
    ),
    # NEW: one sensor for "is anything open / wrong"
    VolvoBinarySensorDescription(
        key="any_door_open",
        device_class=BinarySensorDeviceClass.DOOR,
        on_values=_OPEN,
        api_fields=(
            "frontLeftDoor",
            "frontRightDoor",
            "rearLeftDoor",
            "rearRightDoor",
            "tailgate",
            "hood",
        ),
    ),
    VolvoBinarySensorDescription(
        key="any_window_open",
        device_class=BinarySensorDeviceClass.WINDOW,
        on_values=_OPEN,
        api_fields=(
            "frontLeftWindow",
            "frontRightWindow",
            "rearLeftWindow",
            "rearRightWindow",
            "sunroof",
        ),
    ),
    VolvoBinarySensorDescription(
        key="any_tire_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        on_values=_TYRE_BAD,
        api_fields=("frontLeft", "frontRight", "rearLeft", "rearRight"),
    ),
)


_SERVICE_FIELDS = ("timeToService", "distanceToService", "serviceWarning")
_SERVICE_DESCRIPTION = VolvoBinarySensorDescription(
    key="service_due_soon",
    device_class=BinarySensorDeviceClass.PROBLEM,
    on_values=(),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    entities: list[VolvoBinarySensor] = []
    for coordinator in entry.runtime_data.interval_coordinators:
        for description in _DESCRIPTIONS:
            if description.api_fields:
                if any(f in coordinator.data for f in description.api_fields):
                    entities.append(VolvoAggregateBinarySensor(coordinator, description))
            elif description.api_field in coordinator.data:
                entities.append(VolvoBinarySensor(coordinator, description))
        if any(f in coordinator.data for f in _SERVICE_FIELDS):
            entities.append(VolvoServiceSoonSensor(coordinator, _SERVICE_DESCRIPTION))
    async_add_entities(entities)


class VolvoBinarySensor(VolvoEntity, BinarySensorEntity):
    """A binary value reported by the car."""

    entity_description: VolvoBinarySensorDescription

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        if not isinstance(api_field, ApiValue) or not isinstance(api_field.value, str):
            self._attr_is_on = None
            return
        value = api_field.value
        if value.upper() == API_NONE_VALUE:
            self._attr_is_on = None
            self._extra_attrs = {}
            return
        self._attr_is_on = value in self.entity_description.on_values
        # The exact state from Volvo, e.g. "ajar" or "low_pressure".
        self._extra_attrs = {"raw_state": value.lower()}


class VolvoAggregateBinarySensor(VolvoBinarySensor):
    """On if any of several API fields is in an on-state."""

    def _active_fields(self) -> dict[str, ApiValue]:
        data: dict[str, Any] = self.coordinator.data or {}
        return {
            key: data[key]
            for key in self.entity_description.api_fields
            if isinstance(data.get(key), ApiValue)
        }

    @property
    def available(self) -> bool:
        """Available if the API provides at least one of the fields."""
        return self.coordinator.last_update_success and bool(self._active_fields())

    def _refresh_from(self, api_field: Any) -> None:
        self._update_state(None)

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        fields = self._active_fields()
        on_values = self.entity_description.on_values
        active = sorted(k for k, v in fields.items() if v.value in on_values)
        self._attr_is_on = bool(active) if fields else None
        self._extra_attrs = {"active": active}
        stamps = [v.timestamp for v in fields.values() if v.timestamp]
        self._car_timestamp = max(stamps).isoformat() if stamps else None


class VolvoServiceSoonSensor(VolvoBinarySensor):
    """On when service is near: by days, by km, or when the car itself warns.

    The thresholds are set in the integration options. When the sensor turns on
    a persistent notification is created and `volvo_plus_service_soon` fires,
    so automations can send a push message.
    """

    _was_on: bool | None = None

    @property
    def available(self) -> bool:
        """Available if the API provides any service field."""
        data = self.coordinator.data or {}
        return self.coordinator.last_update_success and any(f in data for f in _SERVICE_FIELDS)

    def _refresh_from(self, api_field: Any) -> None:
        self._update_state(None)

    def _update_state(self, api_field: ApiValue | ApiLocation | None) -> None:
        data = self.coordinator.data or {}
        opts = self.coordinator.config_entry.options
        warn_days = int(opts.get(CONF_SERVICE_WARN_DAYS, DEFAULT_SERVICE_WARN_DAYS))
        warn_km = int(opts.get(CONF_SERVICE_WARN_KM, DEFAULT_SERVICE_WARN_KM))

        days = km = None
        if isinstance(f := data.get("timeToService"), ApiValue):
            days = _time_to_service_days(f)
        if isinstance(f := data.get("distanceToService"), ApiValue):
            try:
                km = float(f.value)
            except (TypeError, ValueError):
                km = None
        car_warning = data.get("serviceWarning")

        reasons: list[str] = []
        if days is not None and days <= warn_days:
            reasons.append("time")
        if km is not None and km <= warn_km:
            reasons.append("distance")
        if isinstance(car_warning, ApiValue) and str(car_warning.value).upper() not in (
            "NO_WARNING",
            "UNSPECIFIED",
            "UNKNOWN_WARNING",
        ):
            reasons.append("car_warning")

        known = days is not None or km is not None or isinstance(car_warning, ApiValue)
        on = bool(reasons) if known else None
        self._attr_is_on = on
        self._extra_attrs = {
            "days_left": days,
            "km_left": km,
            "warn_at_days": warn_days,
            "warn_at_km": warn_km,
            "reasons": reasons,
        }

        if self._was_on is False and on and self.hass is not None:
            self._announce(days, km, reasons)
        self._was_on = on

    def _announce(self, days: int | None, km: float | None, reasons: list[str]) -> None:
        vehicle = self.entry.runtime_data.context.vehicle
        sv = str(self.hass.config.language).startswith("sv")
        parts = []
        if days is not None:
            parts.append(f"{days} {'dagar' if sv else 'days'}")
        if km is not None:
            parts.append(f"{km:.0f} km")
        left = " / ".join(parts)
        persistent_notification.async_create(
            self.hass,
            (f"Dags att boka service snart. Kvar: {left}." if sv else f"Service is coming up. Remaining: {left}."),
            title=f"Volvo {vehicle.model}: " + ("service" if sv else "service due soon"),
            notification_id=f"volvo_plus_service_{vehicle.vin}".lower(),
        )
        self.hass.bus.async_fire(
            EVENT_SERVICE_SOON,
            {"vin": vehicle.vin, "days_left": days, "km_left": km, "reasons": reasons},
        )
        self.hass.async_create_task(
            async_notify(
                self.hass,
                self.entry,
                f"Volvo {vehicle.model}",
                (f"Dags att boka service snart. Kvar: {left}." if sv else f"Service is coming up. Remaining: {left}."),
            )
        )
