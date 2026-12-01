"""Volvo Plus: Volvo Cars for Home Assistant, built on the Volvo developer APIs."""

import asyncio
from datetime import timedelta
import logging

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryError,
    ConfigEntryNotReady,
)
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import (
    LocalOAuth2Implementation,
    OAuth2Session,
    async_get_config_entry_implementation,
)
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .api import RequestCounter, VolvoApi, VolvoApiError, VolvoAuthError
from .application_credentials import is_legacy_client
from .auth import VolvoTokenProvider
from .const import (
    CONF_VIN,
    DOMAIN,
    PLATFORMS,
    VOLVOID_MIGRATION_DEADLINE,
    VOLVOID_MIGRATION_URL,
)
from .coordinator import (
    VolvoConfigEntry,
    VolvoContext,
    VolvoFastCoordinator,
    VolvoMediumCoordinator,
    VolvoRuntimeData,
    VolvoSlowCoordinator,
    VolvoVerySlowCoordinator,
)
from .alerts import VolvoSecurityWatcher
from .panel import async_register_panel, async_unregister_panel
from .scheduler import VolvoScheduler
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

COUNTER_STORE_VERSION = 1
COUNTER_SAVE_INTERVAL = timedelta(minutes=5)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration (services only)."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: VolvoConfigEntry) -> bool:
    """Set up Volvo Plus from a config entry."""
    implementation = await async_get_config_entry_implementation(hass, entry)
    _async_check_volvoid_migration(hass, entry, implementation)

    oauth_session = OAuth2Session(hass, entry, implementation)
    web_session = async_get_clientsession(hass)

    # The request counter survives restarts so the daily number stays honest.
    store: Store[dict] = Store(
        hass, COUNTER_STORE_VERSION, f"{DOMAIN}_{entry.entry_id}_requests"
    )
    counter = RequestCounter()
    counter.restore(await store.async_load())

    api = VolvoApi(
        web_session,
        VolvoTokenProvider(oauth_session),
        entry.data[CONF_API_KEY],
        entry.data[CONF_VIN],
        counter,
    )

    try:
        vehicle = await api.async_get_vehicle()
        commands = await api.async_get_commands()
    except VolvoAuthError as err:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN,
            translation_key="unauthorized",
            translation_placeholders={"message": err.message},
        ) from err
    except VolvoApiError as err:
        raise ConfigEntryNotReady from err

    if vehicle is None:
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="no_vehicle")

    context = VolvoContext(api, vehicle, commands, counter)

    fast = VolvoFastCoordinator(hass, entry, context)
    medium = VolvoMediumCoordinator(hass, entry, context)
    slow = VolvoSlowCoordinator(hass, entry, context)
    very_slow = VolvoVerySlowCoordinator(hass, entry, context)

    await asyncio.gather(
        *(c.async_config_entry_first_refresh() for c in (fast, medium, slow, very_slow))
    )

    runtime = VolvoRuntimeData(fast, medium, slow, very_slow, context)
    entry.runtime_data = runtime

    async def _save_counter(_now=None) -> None:
        await store.async_save(counter.as_dict())

    runtime.unsub.append(
        async_track_time_interval(hass, _save_counter, COUNTER_SAVE_INTERVAL)
    )
    entry.async_on_unload(_save_counter)  # type: ignore[arg-type]

    @callback
    def _unsub_all() -> None:
        for unsub in runtime.unsub:
            unsub()

    entry.async_on_unload(_unsub_all)

    scheduler = VolvoScheduler(hass, entry)
    runtime.scheduler = scheduler
    await scheduler.async_load()
    entry.async_on_unload(scheduler.async_unload)

    watcher = VolvoSecurityWatcher(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    watcher.async_start()
    entry.async_on_unload(watcher.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await async_register_panel(hass)

    @callback
    def _unregister_panel() -> None:
        async_unregister_panel(hass)

    entry.async_on_unload(_unregister_panel)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: VolvoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: VolvoConfigEntry) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


def _async_check_volvoid_migration(
    hass: HomeAssistant, entry: VolvoConfigEntry, implementation: object
) -> None:
    """Warn if the Volvo API application still uses the legacy Volvo ID."""
    issue_id = f"volvoid_migration_{entry.entry_id}"
    if isinstance(implementation, LocalOAuth2Implementation) and is_legacy_client(
        implementation.client_id
    ):
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="volvoid_migration",
            translation_placeholders={
                "name": entry.title,
                "deadline": VOLVOID_MIGRATION_DEADLINE.isoformat(),
            },
            learn_more_url=VOLVOID_MIGRATION_URL,
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
