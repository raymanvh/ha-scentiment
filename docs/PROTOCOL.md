# Scentiment Bluetooth protocol

From the official Android app (`com.root.scentiment` 1.2.9). **Seen** means confirmed on a Pro 2 with firmware 2.30; the rest is only from the app's code.

## Characteristics

All in service `00000180-0000-1000-8000-00805f9b34fb`.

| UUID | Use |
| --- | --- |
| `0000dead-…` | Write commands |
| `0000fef3-…` | Status: read or notify |
| `0000fef4-…` | Device info: read |

## Commands

Compact JSON followed by `-|`:

```
{"action":"TURN_ON","payload":{"on":1}}-|
```

This integration also writes a bare `-|` before each command, as ha-scentiment-ble does. The app doesn't.

| Action | Payload | Seen |
| --- | --- | --- |
| `TURN_ON` | `{"on":0}` or `{"on":1}` | Yes |
| `SET_LEVEL` | `{"intensity":1}` to `3` | Yes |
| `SET_RGB_LED` | `{"on":0}` or `{"on":1}` | No answer on a Pro 2 |
| `SET_RGB_LEVEL` | `{"red":0-255,"green":0-255,"blue":0-255}` | No answer on a Pro 2 |
| `SECRET_COMMAND` | `{"command":"restart"}` | Yes. It restarts without acknowledging the write |
| `SYNC_TIME` | `{"serverTime":<unix seconds>}` | |
| `PING` | none | |

The app also has commands for factory reset, Wi-Fi setup and firmware updates, which this integration doesn't use. It sends schedules (`UPDATE_PROFILE`) only through the cloud. Whether the diffuser would take one over Bluetooth is unknown.

## Status

Full status, as JSON:

```
{"data":[85,170,11,255,1,0,200,0,3,1,0,1,1,0,240,106]}
```

| Index | Meaning (the app's names) | Notes |
| --- | --- | --- |
| 0, 1 | Header | 85, 170 |
| 4 | Power | 1 = on. **Seen** |
| 5 | Charging | The app treats 1 and 2 as charging |
| 6 | Battery | A Pro 2 reports 200 |
| 7 | Oil level | 0 empty, 1–33 low, 34–66 medium, 67–100 high. On the Plug-In: 0 empty, 1 filled |
| 8 | Fan speed | |
| 9 | Level | 1–3. **Seen** |
| 10 | Working hours | |
| 11 | Pump | On a Pro 2 it goes on and off while the diffuser is on |
| 12 | Light switch | |
| 13 | Restore factory | |

Short messages:

| Message | Meaning |
| --- | --- |
| `S:1,L:1,C:2,Bat:200` | Power, level, charging (0 on battery, 1 charging, 2 full), battery. **Seen** |
| `enable:1` | Power. **Seen** |
| `level:2` | Level. **Seen** |
| `battery:80` | Battery |
| `set_rgb_led:1` | Light on/off |
| `set_rgb_level:255,0,0` | Light colour |
| `set_warm_led:1` | Warm light on/off. The app has no command for it |

## Device info

```
03|Pro|Black|AABBCCDDEEFF|2.30|true|2
```

Manufacturer, model, variant, Wi-Fi MAC, firmware, Wi-Fi set up, Wi-Fi status. The app treats status 2 and 3 as connected.
