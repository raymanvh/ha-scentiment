"""The diffuser itself: on/off and Low/Medium/High."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import protocol
from .coordinator import ScentimentConfigEntry, ScentimentCoordinator
from .entity import ScentimentEntity

LEVELS = {"Low": 1, "Medium": 2, "High": 3}
PRESETS = {level: preset for preset, level in LEVELS.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the diffuser entity."""
    async_add_entities([ScentimentFan(entry.runtime_data)])


class ScentimentFan(ScentimentEntity, FanEntity):
    """The diffuser."""

    _attr_name = None
    _attr_preset_modes = list(LEVELS)
    _attr_supported_features = (
        FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF | FanEntityFeature.PRESET_MODE
    )

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "fan")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.power

    @property
    def preset_mode(self) -> str | None:
        return PRESETS.get(self.coordinator.data.level) if self.is_on else None

    async def async_turn_on(
        self, percentage: int | None = None, preset_mode: str | None = None, **kwargs: Any
    ) -> None:
        await self.coordinator.async_turn_on(LEVELS[preset_mode] if preset_mode else None)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self.coordinator.async_turn_on(LEVELS[preset_mode])

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_send(protocol.set_power(False))
