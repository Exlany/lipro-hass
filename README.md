# Lipro Smart Home for Home Assistant

[![CI](https://github.com/Exlany/lipro-hass/actions/workflows/ci.yml/badge.svg)](https://github.com/Exlany/lipro-hass/actions/workflows/ci.yml)
[![CodeQL](https://github.com/Exlany/lipro-hass/actions/workflows/codeql.yml/badge.svg)](https://github.com/Exlany/lipro-hass/actions/workflows/codeql.yml)
[![License](https://img.shields.io/github/license/Exlany/lipro-hass?style=flat-square)](LICENSE)

[中文说明](README_zh.md) | English | [Changelog](CHANGELOG.md)

`lipro-hass` integrates Lipro smart home devices into Home Assistant through the Lipro cloud service, supporting lights, curtains, fans, switches, outlets, bathroom heaters, sensors, and firmware updates.

- **Minimum Home Assistant version:** `2026.10.4`
- **Integration version:** `1.0.5`

## Features

- **Automatic Device Sync:** Discovers and syncs devices already paired in the Lipro app, with optional cloud-room to Home Assistant area mapping.
- **Real-Time Updates:** Uses MQTT push for instant state updates, with cloud polling as a reliable fallback.
- **Broad Device Coverage:** Supports lights, covers, switches, fans, bathroom heaters, binary sensors, power/energy sensors, preset selects, and OTA firmware updates.
- **Ready-to-Use Blueprints:** Includes automation blueprints for motion-activated lighting and device offline alerts.
- **Built-In Diagnostics:** Exports automatically redacted Home Assistant diagnostics for safe troubleshooting.

## Supported Platforms

| Platform | Capabilities |
| --- | --- |
| `light` | On/off, brightness, color temperature |
| `cover` | Open/close, stop, position |
| `switch` | On/off, outlet control, panel/lighting feature toggles |
| `fan` | On/off, speed, preset modes |
| `climate` | Bathroom heater modes and presets |
| `binary_sensor` | Motion, door/window, light level, connectivity, low battery |
| `sensor` | Power, energy, battery level, Wi-Fi signal |
| `select` | Wind direction, heater light, color temperature presets |
| `update` | Firmware version detection and OTA updates |

## Installation

### Option 1: HACS (Recommended)

1. Open **HACS** in Home Assistant and go to **Integrations**.
2. Click the top-right menu (`⋮`) → **Custom repositories**.
3. Add `https://github.com/Exlany/lipro-hass` with category **Integration**.
4. Search for **Lipro Smart Home** and install it.
5. Restart Home Assistant.

### Option 2: One-Click Install Script

Automatically installs the latest tagged release:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh)
```

If `curl` is unavailable:

```bash
wget -qO- https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh | bash
```

To install a specific release tag:

```bash
ARCHIVE_TAG=v1.0.4 bash <(curl -fsSL https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh)
```

### Option 3: Manual Installation

1. Download the latest release `.zip` from [GitHub Releases](https://github.com/Exlany/lipro-hass/releases).
2. Extract the archive and copy `custom_components/lipro` into your Home Assistant `config/custom_components/` directory.
3. Restart Home Assistant.

## Configuration

Click the badge below to launch the setup flow directly in your Home Assistant instance:

[![Open your Home Assistant instance and start setting up Lipro](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=lipro)

Or configure manually:

1. Go to **Settings** → **Devices & Services** → **Add Integration**.
2. Search for **Lipro Smart Home**.
3. Enter your Lipro account phone number and password.
4. Choose **Add all** to sync all account devices. Choose **Select manually** to pick which devices to import and keep in sync.

To change a manual selection later, update **Device serial numbers** under **Configure → Show advanced settings**.

> **Tip:** If you change your Lipro account password later, use **Reconfigure** on the integration card instead of deleting and re-adding the integration.

## Usage

### Automation Blueprints

- **Motion Light:**
  [![Import Motion Light Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Exlany/lipro-hass/main/blueprints/automation/lipro/motion_light.yaml)
- **Device Offline Alert:**
  [![Import Device Offline Alert Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Exlany/lipro-hass/main/blueprints/automation/lipro/device_offline_alert.yaml)

For manual import, copy the files from `blueprints/automation/lipro/` into your Home Assistant `config/blueprints/automation/lipro/` directory.

### Common Services

| Service | Purpose |
| --- | --- |
| `lipro.refresh_devices` | Refresh the device list after adding or removing devices in the Lipro app |
| `lipro.get_schedules` | Query recurring weekly device schedules |
| `lipro.add_schedule` | Create a recurring weekly device schedule |
| `lipro.delete_schedules` | Delete device schedules by ID |
| `lipro.send_command` | Send a raw cloud command to a device (advanced) |

## Options

Configure these anytime under **Settings** → **Devices & Services** → **Lipro Smart Home** → **Configure**:

- **General:** Cloud polling interval (`10–300 s`), MQTT real-time updates, outlet power monitoring, and optional anonymous device/error sharing.
- **Advanced:** Power query interval (`30–300 s`, default `300 s`), API request timeout (`10–60 s`), debug mode (diagnostics and verbose logs), auto turn-on when adjusting brightness/color temperature while off, forced cloud-room to HA area sync, command result verification, and device filters (by Home, Model, Wi-Fi SSID, or Device ID).

## Troubleshooting

See the full guide in [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

Quick checks:

- **Device missing:** Confirm the device is paired in the Lipro app, then run `lipro.refresh_devices`.
- **Login failed:** Verify your phone number and password still work in the Lipro app, then use **Reconfigure**.
- **Slow state updates:** Keep MQTT enabled and shorten the polling interval if needed.

Home Assistant diagnostics exported by this integration are automatically redacted and safe to share in support issues.

## Known Limitations

- Relies on the Lipro cloud API; local-only control is not supported.
- Devices must be paired in the Lipro app before they appear in Home Assistant.
- Gateway devices act as bridges and do not create standalone Home Assistant entities.
- High-frequency commands may trigger cloud-side rate limits.
- Available entities and features vary by hardware model.

## Support & Documentation

- **Questions & Bug Reports:** [SUPPORT.md](SUPPORT.md)
- **Security Vulnerabilities:** [SECURITY.md](SECURITY.md)
- **Developer & Architecture Docs:** [docs/README.md](docs/README.md)

## Disclaimer

This project is an independent community integration based on reverse engineering of the Lipro cloud API and is not affiliated with or endorsed by Lipro.
