"""Shared fixtures: a fake diffuser that answers like a real Pro 2."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.const import CONF_ADDRESS
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.scentiment import coordinator, protocol
from custom_components.scentiment.const import DOMAIN

ADDRESS = "AA:BB:CC:DD:EE:FF"
# Real messages from a Pro 2, on at Low with an empty tank (device ID replaced).
INFO = "03|Pro|Black|AABBCCDDEEFF|2.30|true|2"
FRAME = '{"data":[85,170,11,255,1,0,200,0,3,1,0,1,1,0,240,106]}'


class FakeDiffuser:
    """Stands in for the Bluetooth client."""

    def __init__(self) -> None:
        self.commands: list[dict] = []
        self.info = INFO
        self.write_error: Exception | None = None
        self.notify = None
        self.lose_connection = None
        self.disconnected = False

    async def connect(self, _client_class, _device, _name, disconnected_callback):
        self.lose_connection = lambda: disconnected_callback(self)
        return self

    async def disconnect(self) -> None:
        self.disconnected = True

    async def read_gatt_char(self, uuid: str) -> bytearray:
        return bytearray((self.info if uuid == protocol.INFO_UUID else FRAME).encode())

    async def start_notify(self, uuid: str, callback) -> None:
        self.notify = lambda text: callback(None, bytearray(text.encode()))

    async def write_gatt_char(self, uuid: str, data: bytes, response: bool) -> None:
        if self.write_error:
            raise self.write_error
        assert data.endswith(protocol.TERMINATOR)
        if data == protocol.TERMINATOR:
            return
        command = json.loads(data.removesuffix(protocol.TERMINATOR))
        self.commands.append(command)
        if command["action"] == "TURN_ON":
            self.notify(f"enable:{command['payload']['on']}")
        elif command["action"] == "SET_LEVEL":
            self.notify(f"level:{command['payload']['intensity']}")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations, enable_bluetooth):
    """Enable custom integrations and Bluetooth in all tests."""
    return


@pytest.fixture
def diffuser():
    fake = FakeDiffuser()
    with (
        patch.object(coordinator, "establish_connection", fake.connect),
        patch.object(
            coordinator.bluetooth,
            "async_ble_device_from_address",
            return_value=SimpleNamespace(address=ADDRESS),
        ),
        patch.object(coordinator, "POWER_ON_SECONDS", 0),
        patch.object(coordinator, "INFO_SECONDS", 0.05),
    ):
        yield fake


@pytest.fixture
async def entry(hass, diffuser):
    """A set-up entry with the fake diffuser connected."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Scentiment Diffuser",
        unique_id=ADDRESS,
        data={CONF_ADDRESS: ADDRESS},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    for _ in range(20):
        await asyncio.sleep(0)
    await hass.async_block_till_done()
    yield entry
    await hass.config_entries.async_unload(entry.entry_id)
