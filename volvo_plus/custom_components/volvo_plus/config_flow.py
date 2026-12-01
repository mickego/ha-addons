"""Config flow for Volvo Plus."""

from collections.abc import Mapping
import logging
from typing import Any

try:  # Home Assistant moved from voluptuous to probatio (same API)
    import probatio as vol
except ImportError:  # pragma: no cover - older Home Assistant
    import voluptuous as vol  # type: ignore[no-redef]

from yarl import URL

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY, CONF_TOKEN
from homeassistant.core import callback
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.config_entry_oauth2_flow import AbstractOAuth2FlowHandler
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import DAILY_REQUEST_LIMIT, Vehicle, VolvoApi, VolvoApiError
from .schedule_logic import DEFAULT_LEAD_TABLE_TEXT, ScheduleError, parse_lead_table
from .const import (
    BUDGET_LIMIT,
    CONF_ACTIVE_INTERVAL,
    CONF_ADAPTIVE,
    CONF_FAST_INTERVAL,
    CONF_MEDIUM_INTERVAL,
    CONF_SERVICE_WARN_DAYS,
    CONF_SERVICE_WARN_KM,
    CONF_NOTIFY,
    CONF_LEAD_TABLE_ENGINE,
    CONF_LEAD_TABLE_HEAT,
    CONF_MAX_TEMP_ENGINE,
    CONF_MAX_TEMP_HEAT,
    CONF_OUTDOOR,
    CONF_OPEN_ALERT_MIN,
    DEFAULT_OPEN_ALERT_MIN,
    CONF_SLOW_INTERVAL,
    CONF_VERY_SLOW_INTERVAL,
    CONF_VIN,
    DEFAULT_ACTIVE_INTERVAL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_MEDIUM_INTERVAL,
    DEFAULT_SERVICE_WARN_DAYS,
    DEFAULT_SERVICE_WARN_KM,
    DEFAULT_SLOW_INTERVAL,
    DEFAULT_VERY_SLOW_INTERVAL,
    DOMAIN,
    MANUFACTURER,
    MAX_INTERVAL,
    VOLVO_DEV_PORTAL_URL,
    estimate_daily_requests,
)

_LOGGER = logging.getLogger(__name__)

# Only the scopes this integration actually uses. They are a subset of what
# both the new and the legacy Volvo ID server offer, so one list works for
# every API application as long as all scopes were ticked when it was created.
SCOPES = (
    "openid",
    "conve:battery_charge_level",
    "conve:brake_status",
    "conve:climatization_start_stop",
    "conve:command_accessibility",
    "conve:commands",
    "conve:diagnostics_engine_status",
    "conve:diagnostics_workshop",
    "conve:doors_status",
    "conve:engine_status",
    "conve:fuel_status",
    "conve:lock_status",
    "conve:odometer_status",
    "conve:trip_statistics",
    "conve:tyre_status",
    "conve:vehicle_relation",
    "conve:warnings",
    "conve:windows_status",
    "energy:capability:read",
    "energy:state:read",
    # restricted scopes
    "conve:lock",
    "conve:unlock",
    "conve:engine_start_stop",
    "conve:honk_flash",
    "location:read",
)


class VolvoPlusFlowHandler(AbstractOAuth2FlowHandler, domain=DOMAIN):
    """OAuth2 + API key + vehicle picker."""

    DOMAIN = DOMAIN
    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        super().__init__()
        self._vehicles: list[Vehicle] = []
        self._config_data: dict[str, Any] = {}

    @property
    def logger(self) -> logging.Logger:
        """Return the logger."""
        return _LOGGER

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return VolvoPlusOptionsFlow()

    async def async_generate_authorize_url(self) -> str:
        """Add the scopes to the authorize URL."""
        url = URL(await super().async_generate_authorize_url())
        return str(url.update_query(scope=" ".join(SCOPES)))

    async def async_oauth_create_entry(self, data: dict) -> ConfigFlowResult:
        """Called when OAuth finished; ask for the API key next."""
        self._config_data |= (self.init_data or {}) | data
        return await self.async_step_api_key()

    async def async_step_reauth(self, _: Mapping[str, Any]) -> ConfigFlowResult:
        """Re-authenticate after the grant expired."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm re-authentication."""
        if user_input is None:
            return self.async_show_form(
                step_id="reauth_confirm",
                description_placeholders={"name": self._get_reauth_entry().title},
            )
        return await self.async_step_user()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the API key."""
        return await self.async_step_api_key()

    async def async_step_api_key(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the VCC API key and verify it by listing vehicles."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                await self._async_load_vehicles(user_input[CONF_API_KEY])
            except VolvoApiError:
                _LOGGER.exception("Unable to retrieve vehicles")
                errors["base"] = "cannot_load_vehicles"
            if not errors:
                self._config_data |= user_input
                return await self.async_step_vin()

        suggested = user_input or {}
        if user_input is None:
            if self.source == SOURCE_RECONFIGURE:
                self._config_data = dict(self._get_reconfigure_entry().data)
                suggested = self._config_data
            elif self.source == SOURCE_REAUTH:
                # The old API key still works unless the API application changed.
                old = self._get_reauth_entry().data
                if (
                    old.get("auth_implementation")
                    == self._config_data.get("auth_implementation")
                    and CONF_API_KEY in old
                ):
                    try:
                        await self._async_load_vehicles(old[CONF_API_KEY])
                    except VolvoApiError:
                        pass
                    else:
                        self._config_data[CONF_API_KEY] = old[CONF_API_KEY]
                        return await self.async_step_vin()

        schema = self.add_suggested_values_to_schema(
            vol.Schema(
                {
                    vol.Required(CONF_API_KEY): TextSelector(
                        TextSelectorConfig(
                            type=TextSelectorType.TEXT, autocomplete="password"
                        )
                    )
                }
            ),
            {CONF_API_KEY: suggested.get(CONF_API_KEY, "")},
        )
        return self.async_show_form(
            step_id="api_key",
            data_schema=schema,
            errors=errors,
            description_placeholders={"volvo_dev_portal": VOLVO_DEV_PORTAL_URL},
        )

    async def async_step_vin(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the vehicle."""
        errors: dict[str, str] = {}

        if len(self._vehicles) == 1:
            self._config_data[CONF_VIN] = self._vehicles[0].vin
            return await self._async_create_or_update()

        if self.source in (SOURCE_REAUTH, SOURCE_RECONFIGURE):
            # The VIN can't change; add a new entry for another car.
            return await self._async_create_or_update()

        if user_input is not None:
            self._config_data |= user_input
            return await self._async_create_or_update()

        if not self._vehicles:
            errors[CONF_VIN] = "no_vehicles"

        schema = vol.Schema(
            {
                vol.Required(CONF_VIN): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            SelectOptionDict(
                                value=v.vin, label=f"{v.model} ({v.vin})"
                            )
                            for v in self._vehicles
                        ],
                        multiple=False,
                    )
                )
            }
        )
        return self.async_show_form(step_id="vin", data_schema=schema, errors=errors)

    async def _async_create_or_update(self) -> ConfigFlowResult:
        vin = self._config_data[CONF_VIN]
        await self.async_set_unique_id(vin)

        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch()
            return self.async_update_reload_and_abort(
                self._get_reauth_entry(), data_updates=self._config_data
            )
        if self.source == SOURCE_RECONFIGURE:
            self._abort_if_unique_id_mismatch()
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(),
                data_updates=self._config_data,
                reload_even_if_entry_is_unchanged=False,
            )

        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"{MANUFACTURER} {vin}", data=self._config_data
        )

    async def _async_load_vehicles(self, api_key: str) -> None:
        """List the account's vehicles; success proves the key and token work."""
        session = aiohttp_client.async_get_clientsession(self.hass)
        token = self._config_data[CONF_TOKEN][CONF_ACCESS_TOKEN]

        async def _token() -> str:
            return token

        api = VolvoApi(session, _token, api_key)
        self._vehicles = []
        for vin in await api.async_get_vehicles():
            api.vin = vin
            if vehicle := await api.async_get_vehicle():
                self._vehicles.append(vehicle)


class VolvoPlusOptionsFlow(OptionsFlow):
    """Polling options, with a live estimate against Volvo's daily limit."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit polling intervals."""
        errors: dict[str, str] = {}
        current = {
            CONF_FAST_INTERVAL: DEFAULT_FAST_INTERVAL,
            CONF_MEDIUM_INTERVAL: DEFAULT_MEDIUM_INTERVAL,
            CONF_SLOW_INTERVAL: DEFAULT_SLOW_INTERVAL,
            CONF_VERY_SLOW_INTERVAL: DEFAULT_VERY_SLOW_INTERVAL,
            CONF_ACTIVE_INTERVAL: DEFAULT_ACTIVE_INTERVAL,
            CONF_ADAPTIVE: True,
            CONF_SERVICE_WARN_DAYS: DEFAULT_SERVICE_WARN_DAYS,
            CONF_SERVICE_WARN_KM: DEFAULT_SERVICE_WARN_KM,
            CONF_OPEN_ALERT_MIN: DEFAULT_OPEN_ALERT_MIN,
            CONF_NOTIFY: "",
            CONF_OUTDOOR: "",
            CONF_LEAD_TABLE_HEAT: DEFAULT_LEAD_TABLE_TEXT,
            CONF_LEAD_TABLE_ENGINE: DEFAULT_LEAD_TABLE_TEXT,
            **self.config_entry.options,
        }

        if user_input is not None:
            values = {
                key: (
                    bool(v)
                    if key == CONF_ADAPTIVE
                    else str(v).strip()
                    if key in (CONF_NOTIFY, CONF_OUTDOOR, CONF_LEAD_TABLE_HEAT, CONF_LEAD_TABLE_ENGINE)
                    else int(v)
                )
                for key, v in user_input.items()
            }
            for table_key in (CONF_LEAD_TABLE_HEAT, CONF_LEAD_TABLE_ENGINE):
                try:
                    parse_lead_table(values.get(table_key) or DEFAULT_LEAD_TABLE_TEXT)
                except ScheduleError:
                    errors["base"] = "invalid_lead_table"
            estimate = estimate_daily_requests(
                values[CONF_FAST_INTERVAL],
                values[CONF_MEDIUM_INTERVAL],
                values[CONF_SLOW_INTERVAL],
                values[CONF_VERY_SLOW_INTERVAL],
            )
            if not errors and estimate > BUDGET_LIMIT:
                errors["base"] = "budget_exceeded"
            if errors:
                current = {**current, **values}
            else:
                return self.async_create_entry(data=values)

        estimate = estimate_daily_requests(
            int(current[CONF_FAST_INTERVAL]),
            int(current[CONF_MEDIUM_INTERVAL]),
            int(current[CONF_SLOW_INTERVAL]),
            int(current[CONF_VERY_SLOW_INTERVAL]),
        )

        def number(key: str, low: int, high: int, unit: str) -> dict[Any, Any]:
            return {
                vol.Required(key, default=int(current[key])): NumberSelector(
                    NumberSelectorConfig(
                        min=low,
                        max=high,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement=unit,
                    )
                )
            }

        def minutes(key: str) -> dict[Any, Any]:
            return {
                vol.Required(key, default=int(current[key])): NumberSelector(
                    NumberSelectorConfig(
                        min=1,
                        max=MAX_INTERVAL,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                )
            }

        def max_temp(key: str) -> dict[Any, Any]:
            return {
                vol.Optional(
                    key, description={"suggested_value": current.get(key)}
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=-30,
                        max=40,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="°C",
                    )
                )
            }

        schema = vol.Schema(
            {
                **minutes(CONF_FAST_INTERVAL),
                **minutes(CONF_MEDIUM_INTERVAL),
                **minutes(CONF_SLOW_INTERVAL),
                **minutes(CONF_VERY_SLOW_INTERVAL),
                vol.Required(
                    CONF_ADAPTIVE, default=bool(current[CONF_ADAPTIVE])
                ): BooleanSelector(),
                **minutes(CONF_ACTIVE_INTERVAL),
                **number(CONF_SERVICE_WARN_DAYS, 0, 365, "d"),
                **number(CONF_SERVICE_WARN_KM, 0, 20000, "km"),
                **number(CONF_OPEN_ALERT_MIN, 0, 720, "min"),
                vol.Optional(
                    CONF_NOTIFY,
                    description={"suggested_value": str(current[CONF_NOTIFY])},
                ): TextSelector(),
                vol.Optional(
                    CONF_OUTDOOR,
                    description={"suggested_value": str(current[CONF_OUTDOOR]) or None},
                ): EntitySelector(EntitySelectorConfig(domain=["sensor", "weather"])),
                **max_temp(CONF_MAX_TEMP_HEAT),
                **max_temp(CONF_MAX_TEMP_ENGINE),
                vol.Optional(
                    CONF_LEAD_TABLE_HEAT,
                    description={"suggested_value": str(current[CONF_LEAD_TABLE_HEAT])},
                ): TextSelector(TextSelectorConfig(multiline=True)),
                vol.Optional(
                    CONF_LEAD_TABLE_ENGINE,
                    description={"suggested_value": str(current[CONF_LEAD_TABLE_ENGINE])},
                ): TextSelector(TextSelectorConfig(multiline=True)),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "estimate": f"{estimate:,}".replace(",", " "),
                "limit": f"{DAILY_REQUEST_LIMIT:,}".replace(",", " "),
                "budget": f"{BUDGET_LIMIT:,}".replace(",", " "),
            },
        )
