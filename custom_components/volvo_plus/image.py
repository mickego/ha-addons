"""Volvo Plus images: the car as Volvo renders it."""

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import VolvoConfigEntry
from .entity import VolvoBaseEntity, VolvoEntityDescription

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VolvoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up image entities for the URLs Volvo gives us."""
    vehicle = entry.runtime_data.context.vehicle
    entities = [
        VolvoImage(hass, entry, key, url)
        for key, url in (
            ("exterior_image", vehicle.exterior_image_url),
            ("interior_image", vehicle.interior_image_url),
        )
        if url
    ]
    async_add_entities(entities)


class VolvoImage(VolvoBaseEntity, ImageEntity):
    """A static picture of the car."""

    def __init__(
        self, hass: HomeAssistant, entry: VolvoConfigEntry, key: str, url: str
    ) -> None:
        """Initialize."""
        ImageEntity.__init__(self, hass)
        VolvoBaseEntity.__init__(self, entry, VolvoEntityDescription(key=key))
        self._attr_image_url = url
        self._attr_image_last_updated = dt_util.utcnow()
