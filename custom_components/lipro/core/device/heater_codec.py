"""Bit-packing and protocol codecs for Lipro bathroom heater (浴霸) properties.

Verified against official SmartHome Android app (sb7.java, jd1.java, u33.java):
- ``air_out``: ``(windGear << 8) | hotTemp``
- ``light_state``: ``(lightMode << 16) | (brightness << 8) | (1 if fadeState else 0)``
- ``sway`` / ``set_sway``: ``(windDirectionMode << 8) | degree``
- ``hotTemp``: 30..45 C (default 30 C); direct write requires ``(heaterCap & 8) != 0``,
  otherwise fallback to ``air_out = (HEATER_WIND_GEAR_HOT_AUTO << 8) | hotTemp``.
"""

from __future__ import annotations

import math

from ...const.properties import (
    HEATER_DEFAULT_TEMP_CELSIUS,
    HEATER_LIGHT_NIGHT,
    HEATER_LIGHT_OFF,
    HEATER_MAX_TEMP_CELSIUS,
    HEATER_MIN_TEMP_CELSIUS,
    HEATER_MODE_DEFAULT,
    HEATER_OPEN_WINDOW_DURATION_SECONDS,
    HEATER_WIND_GEAR_HOT_AUTO,
    HEATER_WIND_GEAR_NATURE_WEAK,
    HEATER_WIND_GEAR_OFF,
    PROP_BRIGHTNESS,
    PROP_HEATER_AIR_OUT,
    PROP_HEATER_HOT_TEMP,
    PROP_HEATER_LIGHT_STATE,
    PROP_HEATER_MODE_STATE,
    PROP_HEATER_OPEN_WINDOW,
    PROP_HEATER_SWITCH_STATE,
)

# heaterCap bitmask flags verified from SmartHome APK:
# - bit 0 (1): light color temperature writes via CHANGE_STATE (ya4.java:60, sb7.java:4846)
# - bit 1 (2): wind/heating mode feature gate (z39.java:41)
# - bit 2 (4): air gesture sensor support (ww1.java:910, sn7.java:307)
# - bit 3 (8): direct hotTemp writes (sb7.java:4557)
# - bit 4 (16): direct brightness writes (sb7.java:3245)
# - bit 5 (32): ventilation / privacy contract tip (h33.java:78)
HEATER_CAP_LIGHT_COLOR_TEMP = 1
HEATER_CAP_WIND_HEAT_GATE = 2
HEATER_CAP_AIR_GESTURE = 4
HEATER_CAP_DIRECT_HOT_TEMP = 8
HEATER_CAP_DIRECT_BRIGHTNESS = 16
HEATER_CAP_VENT_PRIVACY_TIP = 32
_BYTE_MASK = 0xFF
HEATER_MIN_LIGHT_BRIGHTNESS = 0
HEATER_MAX_LIGHT_BRIGHTNESS = 100
HEATER_MIN_SET_LIGHT_BRIGHTNESS = 1


def _has_heater_cap_bit(heater_cap: int, bit: int) -> bool:
    """Return whether a positive ``heaterCap`` bitmask advertises ``bit``."""
    return heater_cap > 0 and (heater_cap & bit) != 0


def supports_light_color_temp(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises light color-temperature control."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_LIGHT_COLOR_TEMP)


def supports_wind_heat_gate(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises the wind/heating feature gate."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_WIND_HEAT_GATE)


def supports_air_gesture(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises air-gesture control support."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_AIR_GESTURE)


def supports_direct_hot_temp(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises direct ``hotTemp`` writes."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_DIRECT_HOT_TEMP)


def supports_direct_brightness(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises direct ``brightness`` writes."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_DIRECT_BRIGHTNESS)


def supports_vent_privacy_tip(heater_cap: int) -> bool:
    """Return whether ``heaterCap`` advertises the ventilation privacy-contract tip."""
    return _has_heater_cap_bit(heater_cap, HEATER_CAP_VENT_PRIVACY_TIP)


def parse_heater_int(value: object) -> int | None:
    """Parse an integer-like heater wire value safely."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            return int(stripped)
        except ValueError:
            try:
                parsed = float(stripped)
            except ValueError:
                return None
            return int(parsed) if parsed.is_integer() else None
    return None


def parse_heater_float(value: object) -> float | None:
    """Parse a finite float-like heater telemetry value (e.g. ``temperture``) safely."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            result = float(value)
        except OverflowError:
            return None
        return result if math.isfinite(result) else None
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            result = float(stripped)
        except (ValueError, OverflowError):
            return None
        return result if math.isfinite(result) else None
    return None


def normalize_heater_hot_temp(value: object) -> int:
    """Normalize a reported heater target temperature (30..45 C, else 30 C)."""
    parsed = parse_heater_int(value)
    if parsed is None:
        return HEATER_DEFAULT_TEMP_CELSIUS
    if HEATER_MIN_TEMP_CELSIUS <= parsed <= HEATER_MAX_TEMP_CELSIUS:
        return parsed
    return HEATER_DEFAULT_TEMP_CELSIUS


def clamp_heater_hot_temp(value: float) -> int:
    """Clamp a user-requested heater target temperature into 30..45 C."""
    if not math.isfinite(value):
        return HEATER_DEFAULT_TEMP_CELSIUS
    rounded = round(value)
    return max(HEATER_MIN_TEMP_CELSIUS, min(HEATER_MAX_TEMP_CELSIUS, rounded))


def pack_heater_air_out(
    wind_gear: int,
    hot_temp: int = HEATER_DEFAULT_TEMP_CELSIUS,
) -> int:
    """Pack ``(wind_gear, hot_temp)`` into the wire ``air_out`` integer."""
    clamped_gear = max(
        HEATER_WIND_GEAR_OFF,
        min(HEATER_WIND_GEAR_NATURE_WEAK, wind_gear),
    )
    clamped_temp = clamp_heater_hot_temp(hot_temp)
    return ((clamped_gear & _BYTE_MASK) << 8) | (clamped_temp & _BYTE_MASK)


def unpack_heater_air_out(raw: int) -> tuple[int, int]:
    """Unpack wire ``air_out`` integer into ``(wind_gear, hot_temp)``."""
    if raw < 0:
        return 0, 0
    return (raw >> 8) & _BYTE_MASK, raw & _BYTE_MASK


def pack_heater_light_state(
    light_mode: int,
    *,
    brightness: int = HEATER_MAX_LIGHT_BRIGHTNESS,
    fade_state: bool = False,
) -> int:
    """Pack ``(light_mode, brightness, fade_state)`` into wire ``light_state``."""
    clamped_mode = max(HEATER_LIGHT_OFF, min(HEATER_LIGHT_NIGHT, light_mode))
    clamped_brightness = max(
        HEATER_MIN_LIGHT_BRIGHTNESS,
        min(HEATER_MAX_LIGHT_BRIGHTNESS, brightness),
    )
    fade_byte = 1 if fade_state else 0
    return (
        ((clamped_mode & _BYTE_MASK) << 16)
        | ((clamped_brightness & _BYTE_MASK) << 8)
        | fade_byte
    )


def unpack_heater_light_state(raw: int) -> tuple[int, int, bool]:
    """Unpack wire ``light_state`` integer into ``(light_mode, brightness, fade_state)``."""
    if raw < 0:
        return 0, 0, False
    light_mode = (raw >> 16) & _BYTE_MASK
    brightness = (raw >> 8) & _BYTE_MASK
    fade_state = (raw & _BYTE_MASK) != 0
    return light_mode, brightness, fade_state


def pack_heater_sway(wind_direction_mode: int, *, degree: int = 0) -> int:
    """Pack ``(wind_direction_mode, degree)`` into wire ``set_sway`` integer."""
    clamped_mode = max(0, min(_BYTE_MASK, wind_direction_mode))
    clamped_degree = max(0, min(_BYTE_MASK, degree))
    return (clamped_mode << 8) | clamped_degree


def unpack_heater_sway(raw: int) -> tuple[int, int]:
    """Unpack wire ``sway`` integer into ``(wind_direction_mode, degree)``."""
    if raw < 0:
        return 0, 0
    return (raw >> 8) & _BYTE_MASK, raw & _BYTE_MASK


def build_heater_hot_temp_command(
    temperature: float,
    *,
    heater_cap: int = 0,
) -> tuple[dict[str, str], dict[str, str]]:
    """Build wire + optimistic properties for setting heater target temperature.

    Matches SmartHome app ``sb7.java``:
    - When ``heaterCap > 0 and (heaterCap & 8) != 0``, writes ``hotTemp`` directly.
    - Otherwise writes ``air_out = (HEATER_WIND_GEAR_HOT_AUTO << 8) | temp``.
    """
    clamped = clamp_heater_hot_temp(temperature)
    if supports_direct_hot_temp(heater_cap):
        wire = {PROP_HEATER_HOT_TEMP: str(clamped)}
        optimistic = {PROP_HEATER_HOT_TEMP: str(clamped)}
        return wire, optimistic

    packed = pack_heater_air_out(HEATER_WIND_GEAR_HOT_AUTO, clamped)
    wire = {PROP_HEATER_AIR_OUT: str(packed)}
    optimistic = {
        PROP_HEATER_AIR_OUT: str(packed),
        PROP_HEATER_SWITCH_STATE: "1",
        PROP_HEATER_MODE_STATE: str(HEATER_MODE_DEFAULT),
    }
    return wire, optimistic


def build_heater_light_brightness_command(
    brightness: float,
    *,
    heater_cap: int = 0,
    light_mode: int,
    fade_state: bool = False,
) -> tuple[dict[str, str], dict[str, str]]:
    """Build wire + optimistic properties for setting heater light brightness.

    Matches SmartHome app ``sb7.java:3245``:
    - Clamps requested brightness into ``1..100`` (``HEATER_MIN_SET_LIGHT_BRIGHTNESS``..``100``).
    - When ``heaterCap > 0 and (heaterCap & 16) != 0``, writes ``brightness`` directly.
    - Otherwise writes bit-packed ``light_state = (lightMode << 16) | (brightness << 8) | fade``.
    """
    rounded = (
        HEATER_MIN_SET_LIGHT_BRIGHTNESS
        if not math.isfinite(brightness)
        else round(brightness)
    )
    clamped = max(
        HEATER_MIN_SET_LIGHT_BRIGHTNESS,
        min(HEATER_MAX_LIGHT_BRIGHTNESS, rounded),
    )
    if supports_direct_brightness(heater_cap):
        wire = {PROP_BRIGHTNESS: str(clamped)}
        optimistic = {PROP_BRIGHTNESS: str(clamped)}
        return wire, optimistic

    packed = pack_heater_light_state(
        light_mode,
        brightness=clamped,
        fade_state=fade_state,
    )
    wire = {PROP_HEATER_LIGHT_STATE: str(packed)}
    optimistic = {PROP_HEATER_LIGHT_STATE: str(packed)}
    return wire, optimistic


def build_heater_open_window_command(
    duration_seconds: int = HEATER_OPEN_WINDOW_DURATION_SECONDS,
) -> tuple[dict[str, str], dict[str, str]]:
    """Build wire + optimistic properties for heater open-window ventilation.

    Matches SmartHome app ``sb7.java:325``:
    ``PENETRATE`` ``[{"key":"mOpenWindow", "value":"900"}]``.
    """
    clamped = max(1, int(duration_seconds))
    wire = {PROP_HEATER_OPEN_WINDOW: str(clamped)}
    return wire, {}


__all__ = [
    "HEATER_CAP_AIR_GESTURE",
    "HEATER_CAP_DIRECT_BRIGHTNESS",
    "HEATER_CAP_DIRECT_HOT_TEMP",
    "HEATER_CAP_LIGHT_COLOR_TEMP",
    "HEATER_CAP_VENT_PRIVACY_TIP",
    "HEATER_CAP_WIND_HEAT_GATE",
    "HEATER_MAX_LIGHT_BRIGHTNESS",
    "HEATER_MIN_LIGHT_BRIGHTNESS",
    "HEATER_MIN_SET_LIGHT_BRIGHTNESS",
    "build_heater_hot_temp_command",
    "build_heater_light_brightness_command",
    "build_heater_open_window_command",
    "clamp_heater_hot_temp",
    "normalize_heater_hot_temp",
    "pack_heater_air_out",
    "pack_heater_light_state",
    "pack_heater_sway",
    "parse_heater_float",
    "parse_heater_int",
    "supports_air_gesture",
    "supports_direct_brightness",
    "supports_direct_hot_temp",
    "supports_light_color_temp",
    "supports_vent_privacy_tip",
    "supports_wind_heat_gate",
    "unpack_heater_air_out",
    "unpack_heater_light_state",
    "unpack_heater_sway",
]
