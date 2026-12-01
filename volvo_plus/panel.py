"""Registers the Volvo dashboard as a sidebar panel (once for all entries)."""

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PANEL_STATIC_URL, PANEL_URL_PATH, PANEL_VERSION

_LOGGER = logging.getLogger(__name__)
_KEY = f"{DOMAIN}_panel"


def _module_url() -> str:
    return f"{PANEL_STATIC_URL}/volvo-plus-panel.js?v={PANEL_VERSION}"


async def async_register_panel(hass: HomeAssistant) -> None:
    """Serve the panel JS and add the sidebar entry (idempotent)."""
    data = hass.data.setdefault(_KEY, {"registered": False, "users": 0})
    data["users"] += 1
    if data["registered"]:
        return

    if not data.get("static"):
        js_dir = Path(__file__).parent / "frontend"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(js_dir), False)]
        )
        data["static"] = True
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name="volvo-plus-panel",
        sidebar_title="Volvo",
        sidebar_icon="mdi:car-connected",
        module_url=_module_url(),
        embed_iframe=False,
        require_admin=False,
    )
    # Also load the module on every dashboard so the Lovelace cards need no resource.
    frontend.add_extra_js_url(hass, _module_url())
    data["registered"] = True


def async_unregister_panel(hass: HomeAssistant) -> None:
    """Remove the sidebar entry when the last entry is unloaded."""
    data = hass.data.get(_KEY)
    if not data:
        return
    data["users"] -= 1
    if data["users"] <= 0 and data["registered"]:
        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        frontend.remove_extra_js_url(hass, _module_url())
        data["registered"] = False
        data["users"] = 0
