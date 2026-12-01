"""Push notifications through the user's own notify services."""

import logging

from homeassistant.core import HomeAssistant

from .const import CONF_NOTIFY
from .coordinator import VolvoConfigEntry

_LOGGER = logging.getLogger(__name__)

_ACTION_TEXT = {
    "climatization-start": ("Värmaren är startad", "Heater started"),
    "climatization-stop": ("Värmaren är stoppad", "Heater stopped"),
    "engine-start": ("Bilen är startad", "Car started"),
    "engine-stop": ("Motorn är stoppad", "Engine stopped"),
    "lock": ("Bilen är låst", "Car locked"),
}


def _is_sv(hass: HomeAssistant) -> bool:
    return str(hass.config.language).startswith("sv")


def _targets(entry: VolvoConfigEntry) -> list[tuple[str, str]]:
    """Parse "notify.mobile_app_x, mobile_app_y" into (domain, service)."""
    raw = str(entry.options.get(CONF_NOTIFY, "") or "")
    result = []
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        domain, _, name = part.partition(".")
        result.append((domain, name) if name else ("notify", domain))
    return result


async def async_notify(
    hass: HomeAssistant, entry: VolvoConfigEntry, title: str, message: str
) -> None:
    """Send to every configured notify service. Failures are only logged."""
    for domain, name in _targets(entry):
        if not hass.services.has_service(domain, name):
            _LOGGER.warning("Notify service %s.%s does not exist", domain, name)
            continue
        try:
            await hass.services.async_call(
                domain, name, {"title": title, "message": message}, blocking=False
            )
        except Exception:  # noqa: BLE001 - a broken notifier must never break the integration
            _LOGGER.exception("Could not notify via %s.%s", domain, name)


async def async_notify_job(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    action: str,
    success: bool,
    status: str,
    skipped_temp: float | None = None,
) -> None:
    """Tell the user that a scheduled action ran (or failed)."""
    sv = _is_sv(hass)
    sv_text, en_text = _ACTION_TEXT.get(action, (action, action))
    model = entry.runtime_data.context.vehicle.model
    if skipped_temp is not None:
        message = (
            f"Hoppade över: {sv_text.lower()}. Det är {skipped_temp:.0f} °C ute."
            if sv
            else f"Skipped: {en_text.lower()}. It is {skipped_temp:.0f} °C outside."
        )
    elif success:
        message = sv_text if sv else en_text
    else:
        message = (
            f"Misslyckades: {sv_text.lower()} ({status})"
            if sv
            else f"Failed: {en_text.lower()} ({status})"
        )
    await async_notify(hass, entry, f"Volvo {model}", message)
