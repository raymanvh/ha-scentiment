"""Oil level, battery, fan speed and working hours."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ScentimentConfigEntry, ScentimentCoordinator
from .entity import ScentimentEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ScentimentOilSensor(coordinator),
            ScentimentBatterySensor(coordinator),
            ScentimentFanSpeedSensor(coordinator),
            ScentimentWorkingHoursSensor(coordinator),
        ]
    )


class ScentimentOilSensor(ScentimentEntity, SensorEntity):
    """Oil level, in the same four steps as the app.

    The diffuser sends a number from 0 to 100, but it's too rough to show as a percentage.
    """

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["empty", "low", "medium", "high"]

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "oil_level")

    @property
    def native_value(self) -> str | None:
        oil = self.coordinator.data.oil
        if oil is None or not 0 <= oil <= 100:
            return None
        if oil == 0:
            return "empty"
        if oil <= 33:
            return "low"
        if oil <= 66:
            return "medium"
        return "high"


class ScentimentBatterySensor(ScentimentEntity, SensorEntity):
    """Battery level, for models that have a battery. Off by default."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "battery")

    @property
    def native_value(self) -> int | None:
        # A Pro 2 on mains power reports 200, which isn't a battery level.
        battery = self.coordinator.data.battery
        return battery if battery is not None and 0 <= battery <= 100 else None


class ScentimentFanSpeedSensor(ScentimentEntity, SensorEntity):
    """The fan speed number the diffuser reports. Its scale isn't known."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "fan_speed")

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.fan_speed


class ScentimentWorkingHoursSensor(ScentimentEntity, SensorEntity):
    """The "working hours" number the diffuser reports. What it counts isn't known."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        super().__init__(coordinator, "working_hours")

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.working_hours
