"""Derived state accessors reused by ``DeviceState``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...const.properties import (
    DEFAULT_COLOR_TEMP_PERCENT,
    HEATER_DEFAULT_TEMP_CELSIUS,
    HEATER_LIGHT_OFF,
    HEATER_MAX_TEMP_CELSIUS,
    HEATER_MIN_TEMP_CELSIUS,
    HEATER_MODE_DEFAULT,
    HEATER_WIND_GEAR_NATURE_WEAK,
    HEATER_WIND_GEAR_OFF,
    PROP_BATTERY,
    PROP_BRIGHTNESS,
    PROP_CONNECT_STATE,
    PROP_DIRECTION,
    PROP_FAN_GEAR,
    PROP_HEATER_AERATION,
    PROP_HEATER_AIR_OUT,
    PROP_HEATER_AMBIENT_TEMP,
    PROP_HEATER_CAP,
    PROP_HEATER_HOT_TEMP,
    PROP_HEATER_LIGHT_STATE,
    PROP_HEATER_MODE_STATE,
    PROP_HEATER_SWAY,
    PROP_HEATER_SWITCH_STATE,
    PROP_MOVING,
    PROP_POSITION,
    PROP_TEMPERATURE,
    WIND_DIRECTION_AUTO,
)
from .heater_codec import (
    HEATER_MAX_LIGHT_BRIGHTNESS,
    HEATER_MIN_LIGHT_BRIGHTNESS,
    parse_heater_float,
    parse_heater_int,
    supports_direct_hot_temp,
    unpack_heater_air_out,
    unpack_heater_light_state,
    unpack_heater_sway,
)
from .state_math import (
    direction_to_ha,
    kelvin_to_percent_for_bounds,
    percent_to_kelvin_for_bounds,
)

if TYPE_CHECKING:
    from .state import DeviceState

# Curtain ``state`` enum values in SmartHome app (hd1.java: 1=OPENING, 2=CLOSING, 3=STOPPED).
_CURTAIN_STATE_OPENING = 1
_CURTAIN_STATE_CLOSING = 2
_CURTAIN_MOVING_STATES = frozenset({_CURTAIN_STATE_OPENING, _CURTAIN_STATE_CLOSING})
_TRUTHY_SWITCH_TOKENS = frozenset({"1", "true", "on"})
_FALSY_SWITCH_TOKENS = frozenset({"0", "false", "off"})


def percent_to_kelvin_for_device(self: DeviceState, percent: int) -> int:
    """Convert API percentage to Kelvin using device-specific bounds."""
    return percent_to_kelvin_for_bounds(
        percent,
        min_color_temp_kelvin=self.min_color_temp_kelvin,
        max_color_temp_kelvin=self.max_color_temp_kelvin,
    )


def kelvin_to_percent_for_device(self: DeviceState, kelvin: int) -> int:
    """Convert Kelvin back to API percentage."""
    return kelvin_to_percent_for_bounds(
        kelvin,
        min_color_temp_kelvin=self.min_color_temp_kelvin,
        max_color_temp_kelvin=self.max_color_temp_kelvin,
    )


def supports_color_temp(self: DeviceState) -> bool:
    """Return whether color temperature adjustment is supported."""
    return self._supports_color_temp


def is_connected(self: DeviceState) -> bool:
    """Return whether the device is connected."""
    return self.get_bool_property(PROP_CONNECT_STATE, True)


def color_temp(self: DeviceState) -> int:
    """Return color temperature in Kelvin."""
    return self.percent_to_kelvin_for_device(
        self.get_int_property(PROP_TEMPERATURE, DEFAULT_COLOR_TEMP_PERCENT)
    )


def battery_level(self: DeviceState) -> int | None:
    """Return battery level or ``None`` when absent."""
    return self.get_optional_int_property(PROP_BATTERY)


def has_battery(self: DeviceState) -> bool:
    """Return whether battery telemetry exists."""
    return PROP_BATTERY in self.properties


def position(self: DeviceState) -> int:
    """Return curtain position in the 0-100 range."""
    return max(0, min(100, self.get_int_property(PROP_POSITION, 0)))


def is_moving(self: DeviceState) -> bool:
    """Return whether the curtain is currently moving.

    Handles both boolean ``moving`` payloads (``0``/``1``) and SmartHome app
    curtain ``state`` enum values (``1``=OPENING, ``2``=CLOSING, ``3``=STOPPED).
    """
    raw = self.get_property(PROP_MOVING)
    if raw is None:
        return False
    parsed_int = parse_heater_int(raw)
    if parsed_int is not None:
        return parsed_int in _CURTAIN_MOVING_STATES
    return self.get_bool_property(PROP_MOVING)


def direction(self: DeviceState) -> str | None:
    """Return curtain direction in HA-friendly strings."""
    return direction_to_ha(self.get_property(PROP_DIRECTION))


def fan_gear(self: DeviceState) -> int:
    """Return fan gear clamped to the device range."""
    return max(1, min(self.max_fan_gear, self.get_int_property(PROP_FAN_GEAR, 1)))


def _parse_explicit_switch_state(raw: object) -> bool | None:
    """Parse recognized explicit heater switch tokens, or None if unparseable."""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int):
        return raw != 0
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in _TRUTHY_SWITCH_TOKENS:
            return True
        if token in _FALSY_SWITCH_TOKENS:
            return False
    return None


def heater_is_on(self: DeviceState) -> bool:
    """Return whether the heater is powered on."""
    parsed = _parse_explicit_switch_state(self.get_property(PROP_HEATER_SWITCH_STATE))
    if parsed is not None:
        return parsed
    return (
        wind_gear(self) > HEATER_WIND_GEAR_OFF
        or heater_mode(self) > HEATER_MODE_DEFAULT
    )


def heater_mode(self: DeviceState) -> int:
    """Return the heater operating mode from wire ``mode``."""
    return self.get_int_property(PROP_HEATER_MODE_STATE, HEATER_MODE_DEFAULT)


def wind_gear(self: DeviceState) -> int:
    """Return the heater wind gear unpacked from wire ``air_out``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_AIR_OUT))
    if raw is None or raw < 0:
        return HEATER_WIND_GEAR_OFF
    gear, _ = unpack_heater_air_out(raw)
    if HEATER_WIND_GEAR_OFF <= gear <= HEATER_WIND_GEAR_NATURE_WEAK:
        return gear
    return HEATER_WIND_GEAR_OFF


def _parse_valid_heater_temp(value: int | None) -> int | None:
    """Return ``value`` if within valid heater target temperature bounds."""
    if (
        value is not None
        and HEATER_MIN_TEMP_CELSIUS <= value <= HEATER_MAX_TEMP_CELSIUS
    ):
        return value
    return None


def heater_target_temperature(self: DeviceState) -> int:
    """Return heater target temperature (30..45 C) from ``hotTemp`` or ``air_out``.

    Devices advertising ``heaterCap & 8`` use ``hotTemp`` as the authoritative
    field; legacy devices pack target temperature into ``air_out`` so ``air_out``
    takes precedence to avoid stale ``hotTemp`` shadowing fresh telemetry.
    """
    explicit = _parse_valid_heater_temp(
        parse_heater_int(self.get_property(PROP_HEATER_HOT_TEMP))
    )
    packed: int | None = None
    raw_air_out = parse_heater_int(self.get_property(PROP_HEATER_AIR_OUT))
    if raw_air_out is not None and raw_air_out >= 0:
        _, unpacked_temp = unpack_heater_air_out(raw_air_out)
        packed = _parse_valid_heater_temp(unpacked_temp)

    if supports_direct_hot_temp(heater_cap(self)):
        if explicit is not None:
            return explicit
        if packed is not None:
            return packed
    else:
        if packed is not None:
            return packed
        if explicit is not None:
            return explicit
    return HEATER_DEFAULT_TEMP_CELSIUS


def heater_current_temperature(self: DeviceState) -> float | None:
    """Return indoor ambient temperature reported under firmware key ``temperture``."""
    return parse_heater_float(self.get_property(PROP_HEATER_AMBIENT_TEMP))


def heater_cap(self: DeviceState) -> int:
    """Return heater capability bitmask from wire ``heaterCap``."""
    return self.get_int_property(PROP_HEATER_CAP, 0)


def light_mode(self: DeviceState) -> int:
    """Return heater light mode unpacked from wire ``light_state``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_LIGHT_STATE))
    if raw is None or raw < 0:
        return HEATER_LIGHT_OFF
    mode, _, _ = unpack_heater_light_state(raw)
    return mode


def heater_light_brightness(self: DeviceState) -> int:
    """Return heater light brightness from ``light_state`` or fallback ``brightness``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_LIGHT_STATE))
    if raw is not None and raw >= 0:
        _, packed_brightness, _ = unpack_heater_light_state(raw)
        return max(
            HEATER_MIN_LIGHT_BRIGHTNESS,
            min(HEATER_MAX_LIGHT_BRIGHTNESS, packed_brightness),
        )
    explicit = parse_heater_int(self.get_property(PROP_BRIGHTNESS))
    if explicit is not None:
        return max(
            HEATER_MIN_LIGHT_BRIGHTNESS,
            min(HEATER_MAX_LIGHT_BRIGHTNESS, explicit),
        )
    return HEATER_MAX_LIGHT_BRIGHTNESS


def heater_light_fade_state(self: DeviceState) -> bool:
    """Return heater light fade state unpacked from wire ``light_state``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_LIGHT_STATE))
    if raw is None:
        return False
    _, _, fade = unpack_heater_light_state(raw)
    return fade


def aeration_gear(self: DeviceState) -> int:
    """Return heater aeration (ventilation) gear from wire ``aeration``."""
    return self.get_int_property(PROP_HEATER_AERATION, 0)


def aeration_is_on(self: DeviceState) -> bool:
    """Return whether aeration is enabled."""
    return aeration_gear(self) > 0


def wind_direction_mode(self: DeviceState) -> int:
    """Return heater wind direction mode unpacked from wire ``sway``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_SWAY))
    if raw is None:
        return WIND_DIRECTION_AUTO
    mode, _ = unpack_heater_sway(raw)
    return mode


def wind_direction_degree(self: DeviceState) -> int:
    """Return heater fixed wind-direction angle unpacked from wire ``sway``."""
    raw = parse_heater_int(self.get_property(PROP_HEATER_SWAY))
    if raw is None:
        return 0
    _, degree = unpack_heater_sway(raw)
    return degree


__all__ = [
    "aeration_gear",
    "aeration_is_on",
    "battery_level",
    "color_temp",
    "direction",
    "fan_gear",
    "has_battery",
    "heater_cap",
    "heater_current_temperature",
    "heater_is_on",
    "heater_light_brightness",
    "heater_light_fade_state",
    "heater_mode",
    "heater_target_temperature",
    "is_connected",
    "is_moving",
    "kelvin_to_percent_for_device",
    "light_mode",
    "percent_to_kelvin_for_device",
    "position",
    "supports_color_temp",
    "wind_direction_degree",
    "wind_direction_mode",
    "wind_gear",
]
