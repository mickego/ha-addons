"""Minimal async client for the Volvo Cars developer APIs.

Endpoints, headers and field names follow the public Volvo Cars developer portal
(Connected Vehicle v2, Energy v2 and Location v1). The module has no Home
Assistant imports so it can be tested on its own.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from http import HTTPStatus
import logging
from typing import Any

from aiohttp import ClientError, ClientResponseError, ClientSession, ClientTimeout

_LOGGER = logging.getLogger(__name__)

API_URL = "https://api.volvocars.com"
CONNECTED_ENDPOINT = "/connected-vehicle/v2/vehicles"
ENERGY_V2_ENDPOINT = "/energy/v2/vehicles"
LOCATION_ENDPOINT = "/location/v1/vehicles"
REQUEST_TIMEOUT = ClientTimeout(total=30)

# Volvo allows 10,000 requests per day per API application.
DAILY_REQUEST_LIMIT = 10_000


class VolvoApiError(Exception):
    """A request to the Volvo API failed."""

    def __init__(
        self, message: str = "", operation: str = "", *, status: int | None = None
    ) -> None:
        """Initialize the error."""
        super().__init__(message)
        self.message = message
        self.operation = operation
        self.status = status


class VolvoAuthError(VolvoApiError):
    """Authentication or authorization failed (401/403, bad refresh token)."""


class VolvoRateLimitError(VolvoApiError):
    """The daily or per-second request limit was hit (429)."""


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


class RequestCounter:
    """Counts API requests per UTC day, in total and per operation."""

    def __init__(self) -> None:
        """Initialize an empty counter."""
        self.day = _today()
        self.total = 0
        self.by_operation: dict[str, int] = {}

    def _roll(self) -> None:
        today = _today()
        if today != self.day:
            self.day = today
            self.total = 0
            self.by_operation = {}

    def hit(self, operation: str) -> None:
        """Register one request."""
        self._roll()
        self.total += 1
        self.by_operation[operation] = self.by_operation.get(operation, 0) + 1

    @property
    def total_today(self) -> int:
        """Return the number of requests made today."""
        self._roll()
        return self.total

    def as_dict(self) -> dict[str, Any]:
        """Serialize for storage."""
        self._roll()
        return {
            "day": self.day,
            "total": self.total,
            "by_operation": self.by_operation,
        }

    def restore(self, data: dict[str, Any] | None) -> None:
        """Restore a stored counter, if it is from today."""
        if not data or data.get("day") != _today():
            return
        self.total = int(data.get("total", 0))
        self.by_operation = {
            str(k): int(v) for k, v in (data.get("by_operation") or {}).items()
        }


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@dataclass(slots=True)
class ApiValue:
    """One value reported by the car, with the car's own timestamp."""

    value: Any = None
    timestamp: datetime | None = None
    unit: str | None = None
    status: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: Any) -> "ApiValue | None":
        """Create from an API dict."""
        if not isinstance(raw, dict):
            return None
        known = ("value", "timestamp", "updatedAt", "unit", "status")
        return cls(
            value=raw.get("value"),
            timestamp=_parse_time(raw.get("timestamp") or raw.get("updatedAt")),
            unit=raw.get("unit"),
            status=raw.get("status"),
            extra={k: v for k, v in raw.items() if k not in known},
        )

    @property
    def is_error(self) -> bool:
        """Return True if the API flagged this value as an error."""
        return self.status == "ERROR"


@dataclass(slots=True)
class ApiLocation:
    """Vehicle location (GeoJSON feature)."""

    latitude: float
    longitude: float
    altitude: float | None = None
    heading: float | None = None
    timestamp: datetime | None = None

    @classmethod
    def from_dict(cls, raw: Any) -> "ApiLocation | None":
        """Create from the Location API `data` object."""
        if not isinstance(raw, dict):
            return None
        coords = (raw.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            return None
        props = raw.get("properties") or {}
        heading = props.get("heading")
        try:
            heading = float(heading) if heading is not None else None
        except (TypeError, ValueError):
            heading = None
        return cls(
            latitude=float(coords[1]),
            longitude=float(coords[0]),
            altitude=float(coords[2]) if len(coords) > 2 else None,
            heading=heading,
            timestamp=_parse_time(props.get("timestamp")),
        )


@dataclass(slots=True)
class Vehicle:
    """Static vehicle details."""

    vin: str
    model: str
    model_year: int | None
    fuel_type: str
    gearbox: str | None = None
    steering: str | None = None
    upholstery: str | None = None
    external_colour: str | None = None
    battery_capacity_kwh: float | None = None
    exterior_image_url: str | None = None
    interior_image_url: str | None = None

    @classmethod
    def from_dict(cls, raw: Any) -> "Vehicle | None":
        """Create from the vehicle details `data` object."""
        if not isinstance(raw, dict) or not raw.get("vin"):
            return None
        desc = raw.get("descriptions") or raw.get("description") or {}
        images = raw.get("images") or {}
        return cls(
            vin=raw["vin"],
            model=desc.get("model") or "Volvo",
            model_year=raw.get("modelYear"),
            fuel_type=raw.get("fuelType") or "NONE",
            gearbox=raw.get("gearbox"),
            steering=desc.get("steering"),
            upholstery=desc.get("upholstery"),
            external_colour=raw.get("externalColour"),
            battery_capacity_kwh=raw.get("batteryCapacityKWH"),
            exterior_image_url=images.get("exteriorImageUrl"),
            interior_image_url=images.get("internalImageUrl"),
        )

    def has_battery_engine(self) -> bool:
        """Return True for BEV and PHEV."""
        return self.fuel_type in ("ELECTRIC", "PETROL/ELECTRIC", "NONE")

    def has_combustion_engine(self) -> bool:
        """Return True for ICE, MHEV and PHEV."""
        return self.fuel_type in ("DIESEL", "PETROL", "PETROL/ELECTRIC")


@dataclass(slots=True)
class CommandResult:
    """Result of a command."""

    vin: str
    invoke_status: str
    message: str = ""

    @property
    def ok(self) -> bool:
        """Return True if the car accepted the command."""
        return self.invoke_status.upper() in ("COMPLETED", "DELIVERED")


TokenGetter = Callable[[], Awaitable[str]]


class VolvoApi:
    """Async client for one vehicle."""

    def __init__(
        self,
        session: ClientSession,
        token_getter: TokenGetter,
        api_key: str,
        vin: str = "",
        counter: RequestCounter | None = None,
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._token_getter = token_getter
        self.api_key = api_key
        self.vin = vin
        self.counter = counter or RequestCounter()
        # Some Volvo endpoints want no body, some want `{}` on body-less POSTs.
        self._empty_post_body: dict[str, Any] | None = None

    # ---- vehicles ---------------------------------------------------------

    async def async_get_vehicles(self) -> list[str]:
        """List VINs on the account. Scope: conve:vehicle_relation."""
        body = await self._request("GET", f"{API_URL}{CONNECTED_ENDPOINT}", "vehicles")
        return [i["vin"] for i in body.get("data", []) if i.get("vin")]

    async def async_get_vehicle(self, vin: str = "") -> Vehicle | None:
        """Get vehicle details. Scope: conve:vehicle_relation."""
        body = await self._get(CONNECTED_ENDPOINT, "", vin)
        return Vehicle.from_dict(body.get("data"))

    # ---- Connected Vehicle: plain value groups ----------------------------

    async def _async_get_values(
        self, endpoint: str, operation: str
    ) -> dict[str, ApiValue]:
        body = await self._get(endpoint, operation)
        out: dict[str, ApiValue] = {}
        for key, raw in (body.get("data") or {}).items():
            if (value := ApiValue.from_dict(raw)) is not None:
                out[key] = value
        return out

    async def async_get_doors(self) -> dict[str, ApiValue]:
        """Doors and central lock. Scopes: conve:doors_status conve:lock_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "doors")

    async def async_get_windows(self) -> dict[str, ApiValue]:
        """Windows and sunroof. Scope: conve:windows_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "windows")

    async def async_get_tyres(self) -> dict[str, ApiValue]:
        """Tyre pressure states. Scope: conve:tyre_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "tyres")

    async def async_get_diagnostics(self) -> dict[str, ApiValue]:
        """Service and washer fluid. Scope: conve:diagnostics_workshop."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "diagnostics")

    async def async_get_brakes(self) -> dict[str, ApiValue]:
        """Brake fluid. Scope: conve:brake_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "brakes")

    async def async_get_warnings(self) -> dict[str, ApiValue]:
        """Light warnings. Scope: conve:warnings."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "warnings")

    async def async_get_engine(self) -> dict[str, ApiValue]:
        """Oil and coolant. Scope: conve:diagnostics_engine_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "engine")

    async def async_get_engine_status(self) -> dict[str, ApiValue]:
        """Engine running. Scope: conve:engine_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "engine-status")

    async def async_get_odometer(self) -> dict[str, ApiValue]:
        """Odometer. Scope: conve:odometer_status."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "odometer")

    async def async_get_statistics(self) -> dict[str, ApiValue]:
        """Trip and consumption statistics. Scope: conve:trip_statistics."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "statistics")

    async def async_get_fuel(self) -> dict[str, ApiValue]:
        """Fuel level. Scopes: conve:fuel_status conve:battery_charge_level."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "fuel")

    async def async_get_command_accessibility(self) -> dict[str, ApiValue]:
        """Can the car receive commands. Scope: conve:command_accessibility."""
        return await self._async_get_values(CONNECTED_ENDPOINT, "command-accessibility")

    # ---- Energy v2 --------------------------------------------------------

    async def async_get_energy_capabilities(self) -> dict[str, Any]:
        """Return the `getEnergyState` capability map. Scope: energy:capability:read."""
        body = await self._get(ENERGY_V2_ENDPOINT, "capabilities")
        return body.get("getEnergyState") or {}

    async def async_get_energy_state(self) -> dict[str, ApiValue]:
        """Return the energy state. Scope: energy:state:read."""
        body = await self._get(ENERGY_V2_ENDPOINT, "state")
        out: dict[str, ApiValue] = {}
        for key, raw in body.items():
            if (value := ApiValue.from_dict(raw)) is not None:
                out[key] = value
        return out

    # ---- Location v1 ------------------------------------------------------

    async def async_get_location(self) -> ApiLocation | None:
        """Return the last known location. Scope: location:read (restricted)."""
        body = await self._get(LOCATION_ENDPOINT, "location")
        return ApiLocation.from_dict(body.get("data"))

    # ---- commands ---------------------------------------------------------

    async def async_get_commands(self) -> list[str]:
        """List the commands this car supports. Scope: conve:commands."""
        body = await self._get(CONNECTED_ENDPOINT, "commands")
        return [
            item["command"]
            for item in body.get("data", [])
            if isinstance(item, dict) and item.get("command")
        ]

    async def async_execute_command(
        self, command: str, data: dict[str, Any] | None = None
    ) -> CommandResult:
        """Execute a command such as `lock` or `climatization-start`."""
        try:
            body = await self._post(CONNECTED_ENDPOINT, f"commands/{command}", data)
        except VolvoApiError as ex:
            if ex.status != HTTPStatus.UNPROCESSABLE_ENTITY:
                raise
            # The API rejected the command itself; the outcome is unknown.
            return CommandResult(self.vin, "UNKNOWN", ex.message)

        result = body.get("data") or {}
        return CommandResult(
            vin=result.get("vin", self.vin),
            invoke_status=str(result.get("invokeStatus") or ""),
            message=str(result.get("message") or ""),
        )

    # ---- plumbing ---------------------------------------------------------

    def _url(self, endpoint: str, operation: str, vin: str = "") -> str:
        vin = vin or self.vin
        base = f"{API_URL}{endpoint}/{vin}"
        return f"{base}/{operation}" if operation else base

    async def _get(
        self, endpoint: str, operation: str, vin: str = ""
    ) -> dict[str, Any]:
        return await self._request(
            "GET", self._url(endpoint, operation, vin), operation or "vehicle"
        )

    async def _post(
        self, endpoint: str, operation: str, data: dict[str, Any] | None
    ) -> dict[str, Any]:
        url = self._url(endpoint, operation)
        if data is not None:
            return await self._request("POST", url, operation, body=data)

        # Body-less POSTs are documented, but 415 has been seen. Remember which
        # variant works and retry once with the other on a 415.
        preferred = self._empty_post_body
        alternative: dict[str, Any] | None = {} if preferred is None else None
        try:
            return await self._request("POST", url, operation, body=preferred)
        except VolvoApiError as ex:
            if ex.status != HTTPStatus.UNSUPPORTED_MEDIA_TYPE:
                raise
        try:
            result = await self._request("POST", url, operation, body=alternative)
        except VolvoApiError as ex:
            if ex.status == HTTPStatus.UNPROCESSABLE_ENTITY:
                self._empty_post_body = alternative
            raise
        self._empty_post_body = alternative
        return result

    def _redact(self, url: str) -> str:
        vin = self.vin
        return url.replace(vin, "<vin>") if vin else url

    async def _request(
        self,
        method: str,
        url: str,
        operation: str,
        *,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        token = await self._token_getter()
        headers = {"Authorization": f"Bearer {token}", "vcc-api-key": self.api_key}
        if method == "POST":
            headers["Content-Type"] = "application/json"

        self.counter.hit(operation)
        _LOGGER.debug("Request [%s]: %s %s", operation, method, self._redact(url))
        data: dict[str, Any] = {}
        try:
            async with self._session.request(
                method, url, headers=headers, json=body, timeout=REQUEST_TIMEOUT
            ) as response:
                try:
                    parsed = await response.json(content_type=None)
                    data = parsed if isinstance(parsed, dict) else {}
                except (ValueError, ClientError):
                    data = {}
                _LOGGER.debug("Request [%s] status: %s", operation, response.status)
                response.raise_for_status()
                return data
        except ClientResponseError as ex:
            if ex.status == HTTPStatus.NOT_FOUND:
                return {}
            message = ex.message or ""
            if error := data.get("error"):
                message = (
                    f"{error.get('message', '')} {error.get('description', '')}"
                ).strip() or message
            if ex.status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
                raise VolvoAuthError(message, operation, status=ex.status) from None
            if ex.status == HTTPStatus.TOO_MANY_REQUESTS:
                raise VolvoRateLimitError(message, operation, status=ex.status) from None
            raise VolvoApiError(message, operation, status=ex.status) from None
        except (ClientError, TimeoutError) as ex:
            raise VolvoApiError(type(ex).__name__, operation) from ex
