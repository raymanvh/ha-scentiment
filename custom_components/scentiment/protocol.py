"""The diffuser's Bluetooth messages. No Home Assistant code here.

See docs/PROTOCOL.md for where each part comes from.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any

INFO_UUID = "0000fef4-0000-1000-8000-00805f9b34fb"
STATUS_UUID = "0000fef3-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000dead-0000-1000-8000-00805f9b34fb"

# Ends every command. Sent on its own first, it clears any half-received command.
TERMINATOR = b"-|"


@dataclass(frozen=True)
class DiffuserInfo:
    """What the diffuser says about itself."""

    model: str
    variant: str
    firmware: str
    # None if the firmware is too old to say.
    wifi_connected: bool | None = None


@dataclass(frozen=True)
class DiffuserState:
    """Last known state. None means the diffuser hasn't reported it yet."""

    power: bool | None = None
    level: int | None = None
    oil: int | None = None
    battery: int | None = None
    charging: bool | None = None
    fan_speed: int | None = None
    working_hours: int | None = None
    pump: bool | None = None
    light_switch: bool | None = None
    light_on: bool | None = None
    light_rgb: tuple[int, int, int] | None = None
    # The last full status message, kept for diagnostics.
    frame: tuple[int, ...] | None = None


def command(action: str, payload: dict[str, Any] | None = None) -> bytes:
    """Build a command."""
    message: dict[str, Any] = {"action": action}
    if payload is not None:
        message["payload"] = payload
    return json.dumps(message, separators=(",", ":")).encode() + TERMINATOR


def set_power(on: bool) -> bytes:
    return command("TURN_ON", {"on": int(on)})


def set_level(level: int) -> bytes:
    return command("SET_LEVEL", {"intensity": level})


def set_light_power(on: bool) -> bytes:
    return command("SET_RGB_LED", {"on": int(on)})


def set_light_color(rgb: tuple[int, int, int]) -> bytes:
    red, green, blue = rgb
    return command("SET_RGB_LEVEL", {"red": red, "green": green, "blue": blue})


def restart() -> bytes:
    return command("SECRET_COMMAND", {"command": "restart"})


def parse_info(text: str) -> DiffuserInfo | None:
    """Parse e.g. "03|Pro|Black|AABBCCDDEEFF|2.30|true|2"."""
    parts = text.strip().split("|")
    if len(parts) < 5:
        return None
    return DiffuserInfo(
        model=parts[1],
        variant=parts[2],
        firmware=parts[4],
        wifi_connected=parts[6] in ("2", "3") if len(parts) > 6 else None,
    )


def parse_status(text: str, state: DiffuserState) -> DiffuserState | None:
    """Apply a status message to [state]. None if the message isn't understood."""
    text = text.strip()
    try:
        if text.startswith("{"):
            return _parse_frame(json.loads(text), state)
        if text.startswith("S:"):
            return _parse_short(text, state)
        key, _, value = text.partition(":")
        if key == "enable":
            return replace(state, power=int(value) == 1)
        if key == "level":
            return replace(state, level=int(value))
        if key == "battery":
            return replace(state, battery=int(value))
        if key == "set_rgb_led":
            return replace(state, light_on=int(value) == 1)
        if key == "set_rgb_level":
            red, green, blue = (int(part) for part in value.split(","))
            return replace(state, light_rgb=(red, green, blue))
    except (ValueError, TypeError, KeyError):
        pass
    return None


def _parse_frame(message: dict[str, Any], state: DiffuserState) -> DiffuserState | None:
    """Parse {"data":[85,170,11,255,1,0,200,0,3,1,0,1,1,0,240,106]}."""
    frame = tuple(int(number) for number in message["data"])
    if len(frame) < 14 or frame[:2] != (85, 170):
        return None
    return replace(
        state,
        power=frame[4] == 1,
        charging=frame[5] == 1,
        battery=frame[6],
        oil=frame[7],
        fan_speed=frame[8],
        level=frame[9],
        working_hours=frame[10],
        pump=frame[11] == 1,
        light_switch=frame[12] == 1,
        frame=frame,
    )


def _parse_short(text: str, state: DiffuserState) -> DiffuserState:
    """Parse "S:1,L:1,C:2,Bat:200". C is 0 on battery, 1 charging, 2 full."""
    values = {key: int(value) for key, value in (part.split(":") for part in text.split(","))}
    return replace(
        state,
        power=values["S"] == 1,
        level=values["L"],
        charging=values["C"] == 1,
        battery=values["Bat"],
    )
