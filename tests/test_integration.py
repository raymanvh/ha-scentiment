"""The integration in Home Assistant, against a fake diffuser."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from bleak.exc import BleakError
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from custom_components.scentiment.const import DOMAIN
from custom_components.scentiment.diagnostics import async_get_config_entry_diagnostics

from .conftest import ADDRESS

FAN = "fan.scentiment_diffuser"
LIGHT = "light.scentiment_diffuser_light_experimental"


async def test_state_is_known_as_soon_as_it_connects(hass, entry) -> None:
    fan = hass.states.get(FAN)
    assert (fan.state, fan.attributes["preset_mode"]) == ("on", "Low")
    assert hass.states.get("sensor.scentiment_diffuser_oil_level").state == "empty"
    assert hass.states.get("sensor.scentiment_diffuser_fan_speed").state == "3"
    assert hass.states.get("sensor.scentiment_diffuser_working_hours").state == "0"
    assert hass.states.get("binary_sensor.scentiment_diffuser_pump").state == "on"
    assert hass.states.get("binary_sensor.scentiment_diffuser_charging").state == "off"
    assert hass.states.get("binary_sensor.scentiment_diffuser_light_switch").state == "on"
    assert hass.states.get("binary_sensor.scentiment_diffuser_wi_fi").state == "on"
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (device.model, device.sw_version) == ("Pro (Black)", "2.30")


async def test_off_then_on_at_a_level(hass, entry, diffuser) -> None:
    await hass.services.async_call("fan", "turn_off", {"entity_id": FAN}, blocking=True)
    assert hass.states.get(FAN).state == "off"
    await hass.services.async_call(
        "fan", "turn_on", {"entity_id": FAN, "preset_mode": "High"}, blocking=True
    )
    assert hass.states.get(FAN).attributes["preset_mode"] == "High"
    assert diffuser.commands == [
        {"action": "TURN_ON", "payload": {"on": 0}},
        {"action": "TURN_ON", "payload": {"on": 1}},
        {"action": "SET_LEVEL", "payload": {"intensity": 3}},
    ]


async def test_light(hass, entry, diffuser) -> None:
    await hass.services.async_call(
        "light", "turn_on",
        {"entity_id": LIGHT, "rgb_color": [255, 0, 100], "brightness": 128}, blocking=True,
    )
    assert diffuser.commands == [
        {"action": "SET_RGB_LED", "payload": {"on": 1}},
        {"action": "SET_RGB_LEVEL", "payload": {"red": 128, "green": 0, "blue": 50}},
    ]
    diffuser.notify("set_rgb_led:1")
    diffuser.notify("set_rgb_level:128,0,50")
    light = hass.states.get(LIGHT)
    assert light.state == "on"
    assert light.attributes["brightness"] == 128
    assert light.attributes["rgb_color"] == (255, 0, 100)


async def test_restart_button(hass, entry, diffuser) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.scentiment_diffuser_restart"}, blocking=True
    )
    assert diffuser.commands == [
        {"action": "SECRET_COMMAND", "payload": {"command": "restart"}}
    ]


async def test_restart_without_an_answer_is_not_an_error(hass, entry, diffuser) -> None:
    diffuser.write_error = BleakError("gone")
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.scentiment_diffuser_restart"}, blocking=True
    )


async def test_failed_command_is_reported(hass, entry, diffuser) -> None:
    diffuser.write_error = BleakError("gone")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("fan", "turn_off", {"entity_id": FAN}, blocking=True)
    assert hass.states.get(FAN).state == "on"


async def test_reconnects_after_losing_the_connection(hass, entry, diffuser) -> None:
    with patch("custom_components.scentiment.coordinator.RECONNECT_SECONDS", 0.05):
        diffuser.lose_connection()
        await asyncio.sleep(0.01)
        assert hass.states.get(FAN).state == "unavailable"
        await asyncio.sleep(0.1)
    assert hass.states.get(FAN).state == "on"


async def test_wifi_status_is_refreshed(hass, entry, diffuser) -> None:
    diffuser.info = "03|Pro|Black|AABBCCDDEEFF|2.30|true|0"
    await asyncio.sleep(0.1)
    assert hass.states.get("binary_sensor.scentiment_diffuser_wi_fi").state == "off"


async def test_unload_disconnects(hass, entry, diffuser) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert diffuser.disconnected


async def test_diagnostics_leave_out_the_address(hass, entry) -> None:
    diagnostics = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "'oil': 0" in diagnostics
    assert ADDRESS not in diagnostics
    assert ADDRESS.replace(":", "") not in diagnostics


async def test_pick_a_diffuser(hass) -> None:
    heard = [
        SimpleNamespace(name="Scentiment-P B n", address=ADDRESS),
        SimpleNamespace(name="Something else", address="11:22:33:44:55:66"),
    ]
    with (
        patch(
            "custom_components.scentiment.config_flow.async_discovered_service_info",
            return_value=heard,
        ),
        patch("custom_components.scentiment.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": ADDRESS}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"address": ADDRESS}


async def test_nothing_in_range(hass) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "no_devices_found")


async def test_discovery(hass) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_BLUETOOTH},
        data=SimpleNamespace(name="Scentiment-P B n", address=ADDRESS),
    )
    assert result["step_id"] == "confirm"
    with patch("custom_components.scentiment.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["data"] == {"address": ADDRESS}
