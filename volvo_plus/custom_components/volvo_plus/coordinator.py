"""Coordinators: one per update rhythm, so the 10,000 requests/day budget holds."""

from abc import abstractmethod
import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    ApiLocation,
    ApiValue,
    RequestCounter,
    Vehicle,
    VolvoApi,
    VolvoApiError,
    VolvoAuthError,
    VolvoRateLimitError,
)
from .const import (
    BACKOFF_MAX_MINUTES,
    BACKOFF_MIN_MINUTES,
    CONF_ACTIVE_INTERVAL,
    CONF_ADAPTIVE,
    CONF_FAST_INTERVAL,
    CONF_MEDIUM_INTERVAL,
    CONF_SLOW_INTERVAL,
    CONF_VERY_SLOW_INTERVAL,
    DATA_BATTERY_CAPACITY,
    DEFAULT_ACTIVE_INTERVAL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_MEDIUM_INTERVAL,
    DEFAULT_SLOW_INTERVAL,
    DEFAULT_VERY_SLOW_INTERVAL,
    DOMAIN,
    POST_COMMAND_REFRESH_DELAY,
)

_LOGGER = logging.getLogger(__name__)

# After this many consecutive failures of one endpoint its last values are
# dropped and the entities become unavailable.
MAX_STALE_FAILURES = 3

type CoordinatorData = dict[str, Any]  # ApiValue | ApiLocation
type ApiCall = Callable[[], Awaitable[dict[str, Any]]]


@dataclass
class VolvoContext:
    """Shared objects for all coordinators of one vehicle."""

    api: VolvoApi
    vehicle: Vehicle
    supported_commands: list[str]
    counter: RequestCounter


@dataclass
class VolvoRuntimeData:
    """Runtime data stored on the config entry."""

    fast_coordinator: "VolvoFastCoordinator"
    medium_coordinator: "VolvoMediumCoordinator"
    slow_coordinator: "VolvoSlowCoordinator"
    very_slow_coordinator: "VolvoVerySlowCoordinator"
    context: VolvoContext
    unsub: list[Callable[[], None]] = field(default_factory=list)
    scheduler: Any = None  # VolvoScheduler, set during setup

    @property
    def interval_coordinators(self) -> tuple["VolvoBaseCoordinator", ...]:
        """Return all coordinators."""
        return (
            self.fast_coordinator,
            self.medium_coordinator,
            self.slow_coordinator,
            self.very_slow_coordinator,
        )


type VolvoConfigEntry = ConfigEntry[VolvoRuntimeData]


def _valid(value: Any) -> bool:
    if value is None:
        return False
    return not (isinstance(value, ApiValue) and value.is_error)


def _minutes(entry: ConfigEntry, key: str, default: int) -> timedelta:
    return timedelta(minutes=int(entry.options.get(key, default)))


@callback
def schedule_location_update(coordinator: "VolvoBaseCoordinator") -> None:
    """Ask the slow coordinator for a location-only refresh."""
    coordinator.config_entry.runtime_data.slow_coordinator.async_schedule_location_update()


@callback
def schedule_post_command_refresh(entry: VolvoConfigEntry) -> None:
    """Re-read the car shortly after a command so entities catch up."""
    runtime = entry.runtime_data

    async def _later() -> None:
        await asyncio.sleep(POST_COMMAND_REFRESH_DELAY)
        await asyncio.gather(
            runtime.fast_coordinator.async_request_refresh(),
            runtime.medium_coordinator.async_request_refresh(),
            return_exceptions=True,
        )

    entry.async_create_background_task(
        runtime.fast_coordinator.hass, _later(), "volvo_plus post-command refresh"
    )


class VolvoBaseCoordinator(DataUpdateCoordinator[CoordinatorData]):
    """Base coordinator: parallel API calls, stale-value grace, 429 back-off."""

    config_entry: VolvoConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: VolvoConfigEntry,
        context: VolvoContext,
        interval: timedelta,
        name: str,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=name, update_interval=interval
        )
        self.context = context
        self.base_interval = interval
        self._calls: dict[str, ApiCall] = {}
        self._last_ok: dict[str, dict[str, Any]] = {}
        self._failures: dict[str, int] = {}
        self._backoff: timedelta | None = None

    @property
    def desired_interval(self) -> timedelta:
        """Interval to use right now (before back-off)."""
        return self.base_interval

    def _apply_interval(self) -> None:
        if not self._calls:
            self.update_interval = None
        else:
            self.update_interval = self._backoff or self.desired_interval

    async def _async_setup(self) -> None:
        try:
            self._calls = await self._async_determine_calls()
        except VolvoAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="unauthorized",
                translation_placeholders={"message": err.message},
            ) from err
        except VolvoApiError as err:
            raise ConfigEntryNotReady from err
        self._apply_interval()

    async def _async_update_data(self) -> CoordinatorData:
        data: CoordinatorData = {}
        if not self._calls:
            return data

        names = list(self._calls)
        results = await asyncio.gather(
            *(self._calls[n]() for n in names), return_exceptions=True
        )

        any_ok = False
        rate_limited = False
        first_error: Exception | None = None

        for name, result in zip(names, results, strict=True):
            if isinstance(result, VolvoAuthError):
                # Probably every call fails the same way: start re-authentication.
                raise ConfigEntryAuthFailed(
                    translation_domain=DOMAIN,
                    translation_key="unauthorized",
                    translation_placeholders={"message": result.message},
                ) from result

            if isinstance(result, VolvoApiError):
                rate_limited |= isinstance(result, VolvoRateLimitError)
                first_error = first_error or result
                _LOGGER.debug("%s: %s failed: %s", self.name, name, result.message)
                self._failures[name] = self._failures.get(name, 0) + 1
                # Keep the last known values for a few failed rounds so one
                # flaky endpoint doesn't make entities flap to unavailable.
                if self._failures[name] <= MAX_STALE_FAILURES:
                    data |= self._last_ok.get(name, {})
                continue

            if isinstance(result, BaseException):
                raise UpdateFailed(
                    translation_domain=DOMAIN, translation_key="update_failed"
                ) from result

            fresh = {k: v for k, v in result.items() if _valid(v)}
            self._failures[name] = 0
            self._last_ok[name] = fresh
            data |= fresh
            any_ok = True

        if rate_limited:
            current = self._backoff or timedelta(minutes=BACKOFF_MIN_MINUTES / 2)
            self._backoff = min(
                max(current * 2, timedelta(minutes=BACKOFF_MIN_MINUTES)),
                timedelta(minutes=BACKOFF_MAX_MINUTES),
            )
            _LOGGER.warning(
                "%s: Volvo rate limit hit, polling every %s until it recovers",
                self.name,
                self._backoff,
            )
        elif any_ok and self._backoff:
            self._backoff = None
            _LOGGER.info("%s: Volvo API recovered, normal polling resumed", self.name)

        if not any_ok:
            self._apply_interval()
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="update_failed"
            ) from first_error

        data = self._post_process(data)
        self._apply_interval()
        return data

    def _post_process(self, data: CoordinatorData) -> CoordinatorData:
        """Hook for subclasses."""
        return data

    def get_api_field(self, key: str | None) -> Any:
        """Return the value for an API field key, if present."""
        return self.data.get(key) if self.data and key else None

    @abstractmethod
    async def _async_determine_calls(self) -> dict[str, ApiCall]:
        """Return the API calls this coordinator makes."""


class VolvoVerySlowCoordinator(VolvoBaseCoordinator):
    """Diagnostics, tyres, warnings, command accessibility."""

    def __init__(
        self, hass: HomeAssistant, entry: VolvoConfigEntry, context: VolvoContext
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            entry,
            context,
            _minutes(entry, CONF_VERY_SLOW_INTERVAL, DEFAULT_VERY_SLOW_INTERVAL),
            "Volvo Plus very slow",
        )

    async def _async_determine_calls(self) -> dict[str, ApiCall]:
        api = self.context.api
        return {
            "command-accessibility": api.async_get_command_accessibility,
            "diagnostics": api.async_get_diagnostics,
            "tyres": api.async_get_tyres,
            "warnings": api.async_get_warnings,
        }

    def _post_process(self, data: CoordinatorData) -> CoordinatorData:
        vehicle = self.context.vehicle
        if vehicle.has_battery_engine() and vehicle.battery_capacity_kwh:
            data[DATA_BATTERY_CAPACITY] = ApiValue(
                value=vehicle.battery_capacity_kwh, unit="kWh"
            )
        return data


class VolvoSlowCoordinator(VolvoBaseCoordinator):
    """Brakes, engine warnings, odometer and location."""

    def __init__(
        self, hass: HomeAssistant, entry: VolvoConfigEntry, context: VolvoContext
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            entry,
            context,
            _minutes(entry, CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL),
            "Volvo Plus slow",
        )
        self._location_supported = False
        self._location_task: asyncio.Task[None] | None = None

    @callback
    def async_schedule_location_update(self) -> None:
        """Run one location-only update unless one is already running."""
        if not self._location_supported:
            return
        if self._location_task and not self._location_task.done():
            return
        self._location_task = self.config_entry.async_create_background_task(
            self.hass, self._async_update_location(), "volvo_plus location update"
        )

    async def _async_get_location(self) -> dict[str, Any]:
        location = await self.context.api.async_get_location()
        return {"location": location} if location else {}

    async def _async_determine_calls(self) -> dict[str, ApiCall]:
        api = self.context.api
        calls: dict[str, ApiCall] = {
            "brakes": api.async_get_brakes,
            "engine": api.async_get_engine,
            "odometer": api.async_get_odometer,
        }

        # Volvo answers 403 for the location of cars in unsupported regions. We
        # can't know the region beforehand, so a refusal just means no tracker.
        # A real auth problem shows up in the other calls and triggers reauth.
        try:
            location = await api.async_get_location()
        except VolvoAuthError as ex:
            _LOGGER.debug("Location not available for this car: %s", ex.message)
            location = None

        if location is not None:
            calls["location"] = self._async_get_location
            self._location_supported = True
        return calls

    async def _async_update_location(self) -> None:
        try:
            result = await self._async_get_location()
        except VolvoApiError as ex:
            _LOGGER.debug("Location update failed: %s", ex.message)
            return
        if result and (loc := result.get("location")) and isinstance(loc, ApiLocation):
            self.data = dict(self.data or {}) | result
            self.async_update_listeners()


class VolvoMediumCoordinator(VolvoBaseCoordinator):
    """Engine status, statistics, energy state and fuel."""

    def __init__(
        self, hass: HomeAssistant, entry: VolvoConfigEntry, context: VolvoContext
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            entry,
            context,
            _minutes(entry, CONF_MEDIUM_INTERVAL, DEFAULT_MEDIUM_INTERVAL),
            "Volvo Plus medium",
        )
        self._supported_energy: list[str] = []

    @property
    def desired_interval(self) -> timedelta:
        """Poll faster while the car is being driven or is charging."""
        if self.config_entry.options.get(CONF_ADAPTIVE, True) and self._is_active():
            return timedelta(
                minutes=int(
                    self.config_entry.options.get(
                        CONF_ACTIVE_INTERVAL, DEFAULT_ACTIVE_INTERVAL
                    )
                )
            )
        return self.base_interval

    def _is_active(self) -> bool:
        engine = self.get_api_field("engineStatus")
        charging = self.get_api_field("chargingStatus")
        return (
            isinstance(engine, ApiValue)
            and str(engine.value).upper() == "RUNNING"
            or isinstance(charging, ApiValue)
            and str(charging.value).upper() == "CHARGING"
        )

    async def _async_update_data(self) -> CoordinatorData:
        previous = self.get_api_field("engineStatus")
        data = await super()._async_update_data()
        new = data.get("engineStatus")
        if (
            isinstance(previous, ApiValue)
            and str(previous.value).upper() == "RUNNING"
            and isinstance(new, ApiValue)
            and new.value
            and str(new.value).upper() != "RUNNING"
        ):
            # Engine just stopped: the car is parked, grab its position.
            schedule_location_update(self)
        return data

    def _post_process(self, data: CoordinatorData) -> CoordinatorData:
        # Interval depends on the freshly fetched data, so refresh it here.
        self.data = data
        return data

    async def _async_get_energy_state(self) -> dict[str, Any]:
        state = await self.context.api.async_get_energy_state()
        out: dict[str, Any] = {}
        for key, value in state.items():
            if key not in self._supported_energy or value.value is None:
                continue
            # v2 reports per-field status; a field the car lists as supported
            # and that carries a value is usable.
            value.status = "OK"
            out[key] = value
        return out

    async def _async_determine_calls(self) -> dict[str, ApiCall]:
        api = self.context.api
        vehicle = self.context.vehicle
        calls: dict[str, ApiCall] = {
            "engine-status": api.async_get_engine_status,
            "statistics": api.async_get_statistics,
        }

        if vehicle.has_battery_engine():
            capabilities = await api.async_get_energy_capabilities()
            if capabilities.get("isSupported", False):
                self._supported_energy = [
                    # capabilities say chargingSystemStatus, state says chargingStatus
                    "chargingStatus" if key == "chargingSystemStatus" else key
                    for key, value in capabilities.items()
                    if isinstance(value, dict) and value.get("isSupported", False)
                ]
                calls["energy-state"] = self._async_get_energy_state

        if vehicle.has_combustion_engine():
            calls["fuel"] = api.async_get_fuel

        return calls


class VolvoFastCoordinator(VolvoBaseCoordinator):
    """Doors, central lock and windows."""

    def __init__(
        self, hass: HomeAssistant, entry: VolvoConfigEntry, context: VolvoContext
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            entry,
            context,
            _minutes(entry, CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL),
            "Volvo Plus fast",
        )

    async def _async_determine_calls(self) -> dict[str, ApiCall]:
        api = self.context.api
        return {"doors": api.async_get_doors, "windows": api.async_get_windows}

    async def _async_update_data(self) -> CoordinatorData:
        previous = self.get_api_field("centralLock")
        data = await super()._async_update_data()
        new = data.get("centralLock")
        if (
            isinstance(previous, ApiValue)
            and previous.value != "LOCKED"
            and isinstance(new, ApiValue)
            and new.value == "LOCKED"
        ):
            # Car was just locked: it's parked, grab its position.
            schedule_location_update(self)
        return data
