"""Constants for Volvo Plus."""

from datetime import date

from homeassistant.const import Platform

DOMAIN = "volvo_plus"
MANUFACTURER = "Volvo"
PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DEVICE_TRACKER,
    Platform.IMAGE,
    Platform.LOCK,
    Platform.SENSOR,
]

CONF_VIN = "vin"
API_NONE_VALUE = "UNSPECIFIED"
DATA_BATTERY_CAPACITY = "battery_capacity_kwh"

VOLVO_DEV_PORTAL_URL = "https://developer.volvocars.com/account/#your-api-applications"
VOLVOID_MIGRATION_URL = "https://developer.volvocars.com/news/volvoid-migration/"
VOLVOID_MIGRATION_DEADLINE = date(2027, 1, 31)
LEGACY_CLIENT_ID_PREFIX = "dc-"

# --- Polling -----------------------------------------------------------------

CONF_FAST_INTERVAL = "fast_interval"
CONF_MEDIUM_INTERVAL = "medium_interval"
CONF_SLOW_INTERVAL = "slow_interval"
CONF_VERY_SLOW_INTERVAL = "very_slow_interval"
CONF_ADAPTIVE = "adaptive_polling"
CONF_ACTIVE_INTERVAL = "active_interval"
CONF_SERVICE_WARN_DAYS = "service_warn_days"
CONF_SERVICE_WARN_KM = "service_warn_km"
CONF_NOTIFY = "notify_targets"
CONF_OUTDOOR = "outdoor_temp_entity"
CONF_MAX_TEMP_HEAT = "max_temp_climatization"
CONF_LEAD_TABLE_HEAT = "lead_table_climatization"
CONF_LEAD_TABLE_ENGINE = "lead_table_engine"
CONF_MAX_TEMP_ENGINE = "max_temp_engine"
CONF_OPEN_ALERT_MIN = "open_alert_minutes"
DEFAULT_SERVICE_WARN_DAYS = 30
DEFAULT_SERVICE_WARN_KM = 1500
EVENT_SERVICE_SOON = "volvo_plus_service_soon"
EVENT_UNSECURED = "volvo_plus_left_unsecured"
DEFAULT_OPEN_ALERT_MIN = 20

PANEL_URL_PATH = "volvo-plus"
PANEL_STATIC_URL = "/volvo_plus_static"
PANEL_VERSION = "0.7.1"

# minutes
DEFAULT_FAST_INTERVAL = 1  # doors, lock, windows
DEFAULT_MEDIUM_INTERVAL = 2  # engine status, statistics, energy, fuel
DEFAULT_SLOW_INTERVAL = 15  # brakes, engine warnings, odometer, location
DEFAULT_VERY_SLOW_INTERVAL = 30  # diagnostics, tyres, warnings, accessibility
DEFAULT_ACTIVE_INTERVAL = 1  # medium group while driving or charging
MAX_INTERVAL = 1440

# Worst-case API calls per poll of each group (used for the daily budget).
CALLS_FAST = 2
CALLS_MEDIUM = 4
CALLS_SLOW = 4
CALLS_VERY_SLOW = 4
# Refuse settings that would use more than this share of the 10,000/day limit.
BUDGET_LIMIT = 9_000

# 429 back-off
BACKOFF_MIN_MINUTES = 15
BACKOFF_MAX_MINUTES = 60

# Delay before re-reading the car after a successful command (seconds).
POST_COMMAND_REFRESH_DELAY = 8


def estimate_daily_requests(
    fast: int, medium: int, slow: int, very_slow: int
) -> int:
    """Return worst-case API requests per day for the given intervals."""
    per_day = 1440
    return round(
        CALLS_FAST * per_day / fast
        + CALLS_MEDIUM * per_day / medium
        + CALLS_SLOW * per_day / slow
        + CALLS_VERY_SLOW * per_day / very_slow
    )
