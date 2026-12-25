"""The Bluetooth messages."""

import pytest

from custom_components.scentiment import protocol
from custom_components.scentiment.protocol import DiffuserInfo, DiffuserState, parse_status

from .conftest import FRAME, INFO


def test_commands() -> None:
    assert protocol.set_power(True) == b'{"action":"TURN_ON","payload":{"on":1}}-|'
    assert protocol.set_level(3) == b'{"action":"SET_LEVEL","payload":{"intensity":3}}-|'
    assert protocol.set_light_color((1, 2, 3)) == (
        b'{"action":"SET_RGB_LEVEL","payload":{"red":1,"green":2,"blue":3}}-|'
    )


def test_info() -> None:
    assert protocol.parse_info(INFO) == DiffuserInfo("Pro", "Black", "2.30", True)
    assert protocol.parse_info("03|Pro|Black|AABBCCDDEEFF|2.30|true|0").wifi_connected is False
    assert protocol.parse_info("03|Pro|Black|AABBCCDDEEFF|1.0").wifi_connected is None
    assert protocol.parse_info("nonsense") is None


def test_full_status() -> None:
    state = parse_status(FRAME, DiffuserState())
    assert (state.power, state.level, state.oil, state.battery) == (True, 1, 0, 200)
    assert (state.pump, state.fan_speed, state.working_hours) == (True, 3, 0)
    assert (state.charging, state.light_switch) == (False, True)


def test_short_status_keeps_the_rest() -> None:
    state = parse_status("S:0,L:2,C:2,Bat:200", DiffuserState(oil=50, pump=True))
    assert (state.power, state.level, state.oil, state.pump) == (False, 2, 50, True)
    assert state.charging is False


@pytest.mark.parametrize(
    ("text", "changed"),
    [
        ("enable:0", {"power": False}),
        ("level:3", {"level": 3}),
        ("set_rgb_led:1", {"light_on": True}),
        ("set_rgb_level:1,2,3", {"light_rgb": (1, 2, 3)}),
    ],
)
def test_single_values(text: str, changed: dict) -> None:
    assert parse_status(text, DiffuserState()) == DiffuserState(**changed)


@pytest.mark.parametrize(
    "text",
    ["", "hello", "level:x", "S:1", "S:1,L", "{bad", "[]", "{}", '{"data":5}',
     '{"data":[1,2]}', '{"data":[85,170,1]}', "set_rgb_level:1,2"],
)
def test_junk_is_ignored(text: str) -> None:
    assert parse_status(text, DiffuserState()) is None
