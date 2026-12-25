"""Diagnostics for Scentiment. Leaves out the Bluetooth address and entry name."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import ScentimentConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ScentimentConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a diffuser."""
    coordinator = entry.runtime_data
    return {
        "connected": coordinator.connected,
        "info": asdict(coordinator.info) if coordinator.info else None,
        "state": asdict(coordinator.data),
    }
