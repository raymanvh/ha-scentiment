# Scentiment for Home Assistant

<img src="custom_components/scentiment/brand/icon.png" alt="" width="96" align="right">

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/raymanvh/ha-scentiment/actions/workflows/validate.yml/badge.svg)](https://github.com/raymanvh/ha-scentiment/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/raymanvh/ha-scentiment?include_prereleases)](https://github.com/raymanvh/ha-scentiment/releases)

Unofficial Home Assistant integration for [Scentiment](https://scentiment.com) diffusers. It works entirely over Bluetooth: no Scentiment account, no cloud, no internet.

> **Not affiliated with Scentiment.** It uses the diffuser's Bluetooth protocol, worked out from the official Android app. A firmware update could break it.

## What you get

| Entity | What it does |
| --- | --- |
| **Diffuser** (fan) | On/off, and **Low**, **Medium** or **High**. |
| **Oil level** | Empty, Low, Medium or High, the same four steps as the app. |
| **Pump** | On while the diffuser says its pump is running. |
| **Light (experimental)** | On/off, colour and brightness, for models with a colour light. It does nothing on a model without one. |
| **Restart** | Restarts the diffuser. It disconnects and is back within about half a minute. |
| **Wi-Fi** (diagnostic) | Whether the diffuser itself is on Wi-Fi. Checked every 5 minutes. |
| **Charging** (diagnostic) | On while the battery charges. Off when it's full. |
| **Battery** (diagnostic, disabled by default) | Battery level, for models with a battery. |
| **Fan speed**, **Working hours**, **Light switch** (diagnostic) | Values the diffuser reports under these names. What they mean exactly isn't known. |

## What you need

- Home Assistant's **Bluetooth** integration, with an adapter or an [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) (with active connections on) near the diffuser.
- One free connection on it. Home Assistant stays connected to the diffuser.

**The Scentiment app can't connect over Bluetooth while Home Assistant is connected.**

## Which models work

| Model | Status |
| --- | --- |
| **Pro 2** (firmware 2.30) | Tested: on/off, all levels, restart, oil level when empty. It ignored the light commands. |
| Air 2, Mini 2, Plug-In and others | Untested. The official app uses the same commands for them. |

The oil level is only shown in the app for the Pro, Air and Plug-In. The Plug-In only reports empty or filled, so there **Low** means it has oil.

## Installation

### HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=raymanvh&repository=ha-scentiment&category=integration)

Click the button, then **Download** and restart Home Assistant. Or add `https://github.com/raymanvh/ha-scentiment` as a custom repository with category **Integration**.

It uses the same domain (`scentiment`) as [ha-scentiment-ble](https://github.com/provokingchaos/ha-scentiment-ble), so remove that one first.

### Manual

Copy `custom_components/scentiment` into your Home Assistant `config/custom_components/` folder and restart.

## Setup

1. Turn the diffuser on, and close the Scentiment app or turn off your phone's Bluetooth.
2. Home Assistant should show it under **Discovered**. If not: **Settings → Devices & services → Add integration → Scentiment**.

## Schedules

The app can only save schedules through Scentiment's cloud, so this integration leaves them out. Use an automation instead, and delete the schedule in the app so the two don't overlap:

```yaml
triggers:
  - trigger: time
    at: "18:00:00"
    id: start
  - trigger: time
    at: "20:00:00"
    id: stop
actions:
  - if:
      - condition: trigger
        id: start
    then:
      - action: fan.turn_on
        target:
          entity_id: fan.scentiment_diffuser
        data:
          preset_mode: Low
    else:
      - action: fan.turn_off
        target:
          entity_id: fan.scentiment_diffuser
```

## Going fully offline

If the diffuser was set up with the app, it's probably still on your Wi-Fi and reachable from Scentiment's cloud. The **Wi-Fi** sensor shows this. To stop it, block the diffuser in your router. You lose app control over the internet and firmware updates.

## Left out on purpose

Factory reset, Wi-Fi setup and firmware updates. They exist in the protocol, but they're easy to trigger by accident and hard to undo.

## Troubleshooting

- **Not found, or unavailable**: a phone may be connected to it. Close the app or turn off the phone's Bluetooth. Home Assistant tries again every 15 seconds.
- **Reporting a problem**: attach the **diagnostics** from the integration page. They leave out the diffuser's address. For more detail, turn on debug logging there first. Debug logs do include the address.

## Credits

The protocol was read from the official Android app and checked on a Pro 2. [ha-scentiment-ble](https://github.com/provokingchaos/ha-scentiment-ble) and [scent-assistant](https://github.com/mr-sparks/scent-assistant) worked out the basic commands first. Notes are in [docs/PROTOCOL.md](docs/PROTOCOL.md).

"Scentiment" is a trademark of its owner. Use this at your own risk.

## License

MIT
