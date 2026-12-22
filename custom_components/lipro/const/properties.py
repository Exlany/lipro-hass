"""Command and property constants for the Lipro integration."""

from __future__ import annotations

from typing import Final

from .entity_config import DEFAULT_MAX_KELVIN, DEFAULT_MIN_KELVIN

# Commands
CMD_POWER_ON: Final = "POWER_ON"
CMD_POWER_OFF: Final = "POWER_OFF"
CMD_CHANGE_STATE: Final = "CHANGE_STATE"
CMD_PENETRATE: Final = "PENETRATE"
CMD_PENETRATE_MESH: Final = "PENETRATE_MESH"
CMD_PANEL_CHANGE_STATE: Final = "PANEL_CHANGE_STATE"
CMD_PANEL_TOGGLE: Final = "PANEL_TOGGLE"
CMD_LIGHT_RHYTHM_CHANGE: Final = "LIGHT_RHYTHM_CHANGE"
CMD_ECO_DELETE: Final = "ECO_DELETE"
CMD_CURTAIN_OPEN: Final = "CURTAIN_OPEN"
CMD_CURTAIN_CLOSE: Final = "CURTAIN_CLOSE"
CMD_CURTAIN_STOP: Final = "CURTAIN_STOP"

# Wire / Routing identifiers
MESH_GROUP_ID_PREFIX: Final = "mesh_group_"
REMOTE_CONTROLLER_WIRE_DEVICE_TYPE: Final = "ff000040"

# Property keys - Common
PROP_POWER_STATE: Final = "powerState"
PROP_CONNECT_STATE: Final = "connectState"

# Property keys - Light
PROP_BRIGHTNESS: Final = "brightness"
PROP_BRIGHTNESS_DECIMAL: Final = "brightnessDecimal"
PROP_TEMPERATURE: Final = "temperature"
PROP_FADE_STATE: Final = "fadeState"
PROP_GEAR_LIST: Final = "gearList"
PROP_LAST_GEAR_INDEX: Final = "lastGearIndex"
PROP_LIGHT_RHYTHM_STATE: Final = "lightRhythmState"
PROP_UPPER_LED: Final = "upperLed"
PROP_BOOT_LED: Final = "boot_led"
PROP_SWITCH_GEAR_ON_REBOOT: Final = "switchGearOnReboot"
PROP_ECO: Final = "eco"
PROP_ECO_DEL: Final = "ecoDel"

# Property keys - Natural Light (自然光灯 助眠/唤醒)
PROP_SLEEP_AID_ENABLE: Final = "sleepAidEnable"
PROP_WAKE_UP_ENABLE: Final = "wakeUpEnable"

# Property keys - Floor Lamp (落地灯)
PROP_FOCUS_MODE: Final = "focusMode"
PROP_BODY_REACTIVE: Final = "bodyReactive"
PROP_BODY_REACTIVE_LED: Final = "body_reactive_led"
PROP_BODY_REACTIVE_DISTANCE: Final = (
    "body_reactive_distance"  # range 2..5 (so2.java:61)
)
PROP_NO_BODY_TIME: Final = "no_body_time"  # range 1..4 (so2.java:87)
PROP_UP_ON: Final = "up_on"
PROP_DOWN_ON: Final = "down_on"
PROP_UP_BRI: Final = "up_bri"  # range 1..100 (mt8.java:127)
PROP_DOWN_BRI: Final = "down_bri"  # range 1..100 (mt8.java:67)
PROP_UP_TEMP: Final = "up_temp"  # range 0..100 (nt8.java:99)
PROP_DOWN_TEMP: Final = "down_temp"  # range 0..100 (nt8.java:65)
PROP_LED_MODE: Final = "led_mode"
PROP_AUTO_LED: Final = "auto_led"
PROP_AUTO_LED_MODE: Final = "auto_led_mode"  # range 1..3 (mw1.java:66)
PROP_SCREEN_CLOSE: Final = "screen_close"
PROP_TIMER_SCREEN_OFF: Final = "timer_screen_off"
PROP_SEAT_SWITCH: Final = "seatSwitch"
PROP_BEEP_SWITCH: Final = "beepSwitch"
PROP_LDR_AUTO_SWITCH: Final = "ldrAutoSwitch"

# Property keys - Switch Panel (开关面板)
PROP_LED: Final = "led"
PROP_SW_LED: Final = "sw_led"
PROP_MEMORY: Final = "memory"
PROP_PAIR_KEY_FULL: Final = "pairKeyFull"
PROP_PANEL_INFO: Final = "panelInfo"

# Property keys - Bedside Light (床头灯)
PROP_BATTERY: Final = "battery"
PROP_CHARGING: Final = "charging"

# Property keys - Curtain
PROP_POSITION: Final = "position"
PROP_MOVING: Final = "moving"
PROP_DIRECTION: Final = "direction"
PROP_HAS_TRIP: Final = "hasTrip"
PROP_ADJUST_TRIP: Final = "adjustTrip"
PROP_DELETE_TRIP: Final = "deleteTrip"
PROP_MANUAL_START_ENABLE: Final = "manualStartEnable"
PROP_MANUAL_START_ENABLE_LEGACY: Final = "munualStartEnable"

# Property keys - Fan
PROP_FAN_ONOFF: Final = "fanOnoff"
PROP_FAN_GEAR: Final = "fanGear"
PROP_FAN_MODE: Final = "fanMode"

# Property keys - Heater
# Verified against SmartHome Android app (sb7.java, jd1.java, u33.java).
# Heater control writes use CMD_PENETRATE ("PENETRATE").
PROP_HEATER_SWITCH_STATE: Final = "switch_state"
PROP_HEATER_AIR_OUT: Final = "air_out"
PROP_HEATER_HOT_TEMP: Final = "hotTemp"
PROP_HEATER_LIGHT_STATE: Final = "light_state"
PROP_HEATER_AERATION: Final = "aeration"
PROP_HEATER_SET_AERATION: Final = "set_aeration"
PROP_HEATER_MODE_STATE: Final = "mode"
PROP_HEATER_SET_MODE: Final = "set_mode"
PROP_HEATER_SWAY: Final = "sway"
PROP_HEATER_SET_SWAY: Final = "set_sway"
# Firmware MQTT telemetry reports indoor room temperature under the misspelled key
# "temperture". Never alias to "temperature" (which is lighting color temperature).
PROP_HEATER_AMBIENT_TEMP: Final = "temperture"
PROP_HEATER_CAP: Final = "heaterCap"
PROP_HEATER_OPEN_WINDOW: Final = "mOpenWindow"
HEATER_OPEN_WINDOW_DURATION_SECONDS: Final = 900
PROP_PRV_CONTACT: Final = "prvContact"

# Property keys - Sensor
PROP_DOOR_OPEN: Final = "doorOpen"
PROP_ACTIVATED: Final = "human"
PROP_DARK: Final = "dark"
PROP_LOW_BATTERY: Final = "lowBattery"

# Property keys - Network/Device Info (诊断信息)
PROP_IP: Final = "ip"
PROP_WIFI_SSID: Final = "wifi_ssid"
PROP_WIFI_RSSI: Final = "wifi_rssi"
PROP_NET_TYPE: Final = "net_type"
PROP_MAC: Final = "mac"
PROP_VERSION: Final = "version"

# Property keys - Mesh Network (Mesh 网络拓扑)
PROP_MESH_ADDRESS: Final = "address"
PROP_MESH_TYPE: Final = "meshType"
PROP_MESH_GATEWAY: Final = "gateway"
PROP_MESH_NODE_COUNT: Final = "meshNodeCount"
PROP_BLE_MAC: Final = "bleMac"

# Property keys - Infrared / Gateway (红外 / 网关)
PROP_IR_SWITCH: Final = "irSwitch"
PROP_IS_SUPPORT_IR_SWITCH: Final = "isSupportIrSwitch"
PROP_RC_LIST: Final = "rcList"

# Property keys - Metadata (元数据)
PROP_LATEST_SYNC_TIMESTAMP: Final = "latestSyncTimestamp"

# Fan modes
# Runtime/App semantics:
# 0 = 直吹风 (direct), 1 = 自然风 (natural), 2 = 循环风 (cycle), 3 = 柔风 (gentle wind)
FAN_MODE_DIRECT: Final = 0
FAN_MODE_NATURAL: Final = 1
FAN_MODE_CYCLE: Final = 2
FAN_MODE_GENTLE_WIND: Final = 3

# Heater modes
HEATER_MODE_DEFAULT: Final = 0
HEATER_MODE_DEMIST: Final = 1
HEATER_MODE_DRY: Final = 2
HEATER_MODE_GENTLE_WIND: Final = 3

# Heater wind gears (packed into upper byte of air_out: (wind_gear << 8) | hot_temp)
HEATER_WIND_GEAR_OFF: Final = 0
HEATER_WIND_GEAR_HOT_STRONG: Final = 1
HEATER_WIND_GEAR_HOT_WEAK: Final = 2
HEATER_WIND_GEAR_HOT_AUTO: Final = 3
HEATER_WIND_GEAR_NATURE_STRONG: Final = 4
HEATER_WIND_GEAR_NATURE_WEAK: Final = 5

# Heater target temperature bounds (Celsius, verified in sb7.java)
HEATER_MIN_TEMP_CELSIUS: Final = 30
HEATER_MAX_TEMP_CELSIUS: Final = 45
HEATER_DEFAULT_TEMP_CELSIUS: Final = 30

# Light modes for heater
HEATER_LIGHT_OFF: Final = 0
HEATER_LIGHT_MAIN: Final = 1
HEATER_LIGHT_NIGHT: Final = 2

# Aeration (ventilation) gear for heater/bathroom heater
AERATION_OFF: Final = 0
AERATION_STRONG: Final = 1
AERATION_WEAK: Final = 2

# Wind direction modes for heater
WIND_DIRECTION_AUTO: Final = 1
WIND_DIRECTION_FIX: Final = 2

# Color temperature range (Kelvin) - DEFAULT fallback values
# Note: Actual device ranges vary by product (e.g., 3000-4000K, 3000-5000K)
# Device-specific ranges are loaded from product configs and stored in
# device.min_color_temp_kelvin / device.max_color_temp_kelvin
# These constants reference centralized defaults from entity_config.py
MIN_COLOR_TEMP_KELVIN: Final = DEFAULT_MIN_KELVIN
MAX_COLOR_TEMP_KELVIN: Final = DEFAULT_MAX_KELVIN
COLOR_TEMP_RANGE: Final = MAX_COLOR_TEMP_KELVIN - MIN_COLOR_TEMP_KELVIN


def percent_to_kelvin(percent: int) -> int:
    """Convert API temperature percentage (0-100) to Kelvin (2700-6500).

    API uses 0=warmest(2700K), 100=coolest(6500K).
    Input is clamped to 0-100 range.
    """
    percent = max(0, min(100, percent))
    return MIN_COLOR_TEMP_KELVIN + int(percent * COLOR_TEMP_RANGE / 100)


def kelvin_to_percent(kelvin: int) -> int:
    """Convert Kelvin (2700-6500) to API temperature percentage (0-100).

    Input is clamped to valid Kelvin range, output is clamped to 0-100.
    """
    kelvin = max(MIN_COLOR_TEMP_KELVIN, min(MAX_COLOR_TEMP_KELVIN, kelvin))
    return max(
        0, min(100, round((kelvin - MIN_COLOR_TEMP_KELVIN) * 100 / COLOR_TEMP_RANGE))
    )


# Curtain direction values (from API)
DIRECTION_OPENING: Final = "1"
DIRECTION_CLOSING: Final = "0"

# Default color temperature percentage when property is missing
# 34% ≈ 4000K on the default 2700-6500K range (neutral white)
DEFAULT_COLOR_TEMP_PERCENT: Final = 34

# Brightness range
MIN_BRIGHTNESS: Final = 1
MAX_BRIGHTNESS: Final = 100
