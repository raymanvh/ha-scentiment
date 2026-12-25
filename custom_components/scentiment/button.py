"""Restart the diffuser."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import protocol
from .coordinator import ScentimentConfigEntry, ScentimentCoordinator
from .entity import ScentimentEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the restart button."""
    async_add_entities([ScentimentRestartButton(entry.runtime_data)])


class ScentimentRestartButton(ScentimentEntity, ButtonEntity):
    """Restarts the diffuser. Settings are kept."""

    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "restart")

    async def async_press(self) -> None:
        await self.coordinator.async_send(protocol.restart())
