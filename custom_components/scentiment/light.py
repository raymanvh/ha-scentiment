"""The colour light. Experimental: it does nothing on a model without one."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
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
    """Set up the light."""
    async_add_entities([ScentimentLight(entry.runtime_data)])


class ScentimentLight(ScentimentEntity, LightEntity):
    """The colour light. The diffuser has no separate brightness, only red, green and blue."""

    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "light")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.light_on

    @property
    def brightness(self) -> int | None:
        rgb = self.coordinator.data.light_rgb
        return max(rgb) if rgb else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        rgb = self.coordinator.data.light_rgb
        if not rgb or not max(rgb):
            return None
        red, green, blue = (round(part * 255 / max(rgb)) for part in rgb)
        return red, green, blue

    async def async_turn_on(self, **kwargs: Any) -> None:
        commands = [protocol.set_light_power(True)]
        if ATTR_RGB_COLOR in kwargs or ATTR_BRIGHTNESS in kwargs:
            color = kwargs.get(ATTR_RGB_COLOR) or self.rgb_color or (255, 255, 255)
            brightness = kwargs.get(ATTR_BRIGHTNESS) or self.brightness or 255
            red, green, blue = (round(part * brightness / 255) for part in color)
            commands.append(protocol.set_light_color((red, green, blue)))
        await self.coordinator.async_send(*commands)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_send(protocol.set_light_power(False))
