"""Keeps a Bluetooth connection to the diffuser and holds its state."""

from __future__ import annotations

import asyncio
import logging

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from . import protocol
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

RECONNECT_SECONDS = 15
# Firmware and Wi-Fi status are only sent when asked for.
INFO_SECONDS = 300
# The diffuser needs a moment after switching on before it takes a level.
POWER_ON_SECONDS = 0.5

type ScentimentConfigEntry = ConfigEntry[ScentimentCoordinator]


class ScentimentCoordinator(DataUpdateCoordinator[protocol.DiffuserState]):
    """One diffuser. It pushes its state, so there is no update interval."""

    config_entry: ScentimentConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ScentimentConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=entry.title)
        self.address: str = entry.data[CONF_ADDRESS]
        self.data = protocol.DiffuserState()
        self.info: protocol.DiffuserInfo | None = None
        self.connected = False
        self._client: BleakClientWithServiceCache | None = None
        self._send_lock = asyncio.Lock()

    async def async_run(self) -> None:
        """Stay connected until the entry is unloaded (which cancels this)."""
        while True:
            try:
                await self._connect_until_lost()
            except (BleakError, TimeoutError, OSError) as err:
                _LOGGER.debug("%s: connection failed: %s", self.address, err)
            await asyncio.sleep(RECONNECT_SECONDS)

    async def _connect_until_lost(self) -> None:
        device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if device is None:
            _LOGGER.debug("%s: not in range", self.address)
            return
        lost = asyncio.Event()
        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            self.name,
            disconnected_callback=lambda _: lost.set(),
        )
        try:
            await self._read_info(client)
            await client.start_notify(protocol.STATUS_UUID, self._handle_notification)
            # Read the state now; otherwise it's unknown until the next notification.
            status = await client.read_gatt_char(protocol.STATUS_UUID)
            self._handle_status(status.decode(errors="replace"))
            await client.write_gatt_char(protocol.COMMAND_UUID, protocol.TERMINATOR, response=True)
            self._client = client
            self._set_connected(True)
            while not lost.is_set():
                try:
                    await asyncio.wait_for(lost.wait(), INFO_SECONDS)
                except TimeoutError:
                    await self._read_info(client)
        finally:
            self._client = None
            self._set_connected(False)
            await client.disconnect()

    @callback
    def _set_connected(self, connected: bool) -> None:
        if connected == self.connected:
            return
        self.connected = connected
        _LOGGER.info("%s: %s", self.address, "connected" if connected else "disconnected")
        self.async_update_listeners()

    async def _read_info(self, client: BleakClientWithServiceCache) -> None:
        text = (await client.read_gatt_char(protocol.INFO_UUID)).decode(errors="replace")
        _LOGGER.debug("%s: info %r", self.address, text)
        info = protocol.parse_info(text)
        if info is None or info == self.info:
            return
        self.info = info
        registry = dr.async_get(self.hass)
        for device in dr.async_entries_for_config_entry(registry, self.config_entry.entry_id):
            registry.async_update_device(
                device.id, model=f"{info.model} ({info.variant})", sw_version=info.firmware
            )
        self.async_update_listeners()

    @callback
    def _handle_notification(self, _characteristic: object, data: bytearray) -> None:
        self._handle_status(data.decode(errors="replace"))

    @callback
    def _handle_status(self, text: str) -> None:
        state = protocol.parse_status(text, self.data)
        _LOGGER.debug("%s: status %r%s", self.address, text, "" if state else " (not understood)")
        if state is not None:
            self.async_set_updated_data(state)

    async def async_send(self, *commands: bytes) -> None:
        """Send commands. The diffuser then reports its new state itself."""
        async with self._send_lock:
            client = self._client
            if client is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="not_connected"
                )
            try:
                for command in commands:
                    _LOGGER.debug("%s: sending %r", self.address, command)
                    await client.write_gatt_char(
                        protocol.COMMAND_UUID, protocol.TERMINATOR, response=True
                    )
                    await client.write_gatt_char(protocol.COMMAND_UUID, command, response=True)
            except (BleakError, TimeoutError) as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="send_failed",
                    translation_placeholders={"error": str(err)},
                ) from err

    async def async_turn_on(self, level: int | None = None) -> None:
        """Turn on, at [level] if given."""
        if not self.data.power:
            await self.async_send(protocol.set_power(True))
            if level is not None:
                await asyncio.sleep(POWER_ON_SECONDS)
        if level is not None:
            await self.async_send(protocol.set_level(level))

    async def async_restart(self) -> None:
        """Restart the diffuser. It goes down without acknowledging, so that error is expected."""
        try:
            await self.async_send(protocol.restart())
        except HomeAssistantError as err:
            if err.translation_key == "not_connected":
                raise
            _LOGGER.debug("%s: restarting (%s)", self.address, err)
