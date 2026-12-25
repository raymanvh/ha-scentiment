"""Pump, charging, light switch and Wi-Fi status."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ScentimentConfigEntry, ScentimentCoordinator
from .entity import ScentimentEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ScentimentPumpSensor(coordinator),
            ScentimentChargingSensor(coordinator),
            ScentimentLightSwitchSensor(coordinator),
            ScentimentWifiSensor(coordinator),
        ]
    )


class ScentimentPumpSensor(ScentimentEntity, BinarySensorEntity):
    """Whether the pump is running."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "pump")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.pump


class ScentimentChargingSensor(ScentimentEntity, BinarySensorEntity):
    """Whether the battery is charging. Off when it's full."""

    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "charging")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.charging


class ScentimentLightSwitchSensor(ScentimentEntity, BinarySensorEntity):
    """The light switch flag the diffuser reports. Which light it means isn't known."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "light_switch")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.light_switch


class ScentimentWifiSensor(ScentimentEntity, BinarySensorEntity):
    """Whether the diffuser itself is on Wi-Fi, which is how Scentiment's cloud reaches it."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "wifi")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.info.wifi_connected if self.coordinator.info else None
