"""Tiny stand-ins for the Home Assistant modules the logic code imports.

Lets the API client and coordinator logic be tested without installing Home
Assistant. Not a simulation of HA: only what the tests need.
"""

from enum import StrEnum
from typing import Generic, TypeVar
import sys
import types

T = TypeVar("T")


def _mod(name: str, **attrs) -> types.ModuleType:
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module
    return module


class Platform(StrEnum):
    BINARY_SENSOR = "binary_sensor"
    BUTTON = "button"
    DEVICE_TRACKER = "device_tracker"
    IMAGE = "image"
    LOCK = "lock"
    SENSOR = "sensor"


class ConfigEntryAuthFailed(Exception):
    def __init__(self, *args, **kwargs):
        super().__init__(*args)


class ConfigEntryNotReady(Exception):
    def __init__(self, *args, **kwargs):
        super().__init__(*args)


class UpdateFailed(Exception):
    def __init__(self, *args, **kwargs):
        super().__init__(*args)


class ConfigEntry(Generic[T]):
    pass


class DataUpdateCoordinator(Generic[T]):
    def __init__(self, hass, logger, *, config_entry=None, name="", update_interval=None):
        self.hass = hass
        self.logger = logger
        self.config_entry = config_entry
        self.name = name
        self.update_interval = update_interval
        self.data = None
        self.last_update_success = True

    async def async_config_entry_first_refresh(self):
        await self._async_setup()
        self.data = await self._async_update_data()

    async def async_refresh(self):
        try:
            self.data = await self._async_update_data()
            self.last_update_success = True
        except UpdateFailed:
            self.last_update_success = False

    async def async_request_refresh(self):
        await self.async_refresh()

    def async_update_listeners(self):
        pass


if "homeassistant" not in sys.modules or not hasattr(sys.modules["homeassistant"], "_stub"):
    _mod("homeassistant", _stub=True)
    _mod("homeassistant.const", Platform=Platform)
    _mod("homeassistant.config_entries", ConfigEntry=ConfigEntry)
    _mod("homeassistant.core", HomeAssistant=object, callback=lambda f: f)
    _mod(
        "homeassistant.exceptions",
        ConfigEntryAuthFailed=ConfigEntryAuthFailed,
        ConfigEntryNotReady=ConfigEntryNotReady,
    )
    _mod("homeassistant.helpers")
    _mod(
        "homeassistant.helpers.update_coordinator",
        DataUpdateCoordinator=DataUpdateCoordinator,
        UpdateFailed=UpdateFailed,
    )
