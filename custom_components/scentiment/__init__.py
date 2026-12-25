"""Scentiment diffusers over Bluetooth."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import ScentimentConfigEntry, ScentimentCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.FAN,
    Platform.LIGHT,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: ScentimentConfigEntry) -> bool:
    """Set up a diffuser. It doesn't have to be in range yet."""
    coordinator = entry.runtime_data = ScentimentCoordinator(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(hass, coordinator.async_run(), f"scentiment {entry.title}")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ScentimentConfigEntry) -> bool:
    """Unload a diffuser. Home Assistant cancels the connection task."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
