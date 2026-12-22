"""Climate platform for Lipro integration."""

from __future__ import annotations

import logging
import math
from typing import TYPE_CHECKING, Final

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    ATTR_HVAC_MODE,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature

from .const.properties import (
    HEATER_MAX_TEMP_CELSIUS,
    HEATER_MIN_TEMP_CELSIUS,
    HEATER_MODE_DEFAULT,
    HEATER_MODE_DEMIST,
    HEATER_MODE_DRY,
    HEATER_MODE_GENTLE_WIND,
    HEATER_WIND_GEAR_HOT_STRONG,
    HEATER_WIND_GEAR_NATURE_STRONG,
    HEATER_WIND_GEAR_NATURE_WEAK,
    PROP_HEATER_AIR_OUT,
    PROP_HEATER_MODE_STATE,
    PROP_HEATER_SET_MODE,
    PROP_HEATER_SWITCH_STATE,
)
from .core.device.heater_codec import (
    build_heater_hot_temp_command,
    clamp_heater_hot_temp,
    pack_heater_air_out,
    supports_direct_hot_temp,
)
from .entities.base import LiproEntity
from .helpers.platform import (
    add_entry_entities,
    create_platform_entities,
    device_supports_platform,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from . import LiproConfigEntry

# Limit parallel updates to avoid overwhelming the API
PARALLEL_UPDATES = 1
_LOGGER = logging.getLogger(__name__)

# Preset modes
PRESET_DEFAULT: Final = "default"
PRESET_DEMIST: Final = "demist"
PRESET_DRY: Final = "dry"
PRESET_GENTLE_WIND: Final = "gentle_wind"

PRESET_MODES: Final = [PRESET_DEFAULT, PRESET_DEMIST, PRESET_DRY, PRESET_GENTLE_WIND]

MODE_TO_PRESET: Final = {
    HEATER_MODE_DEFAULT: PRESET_DEFAULT,
    HEATER_MODE_DEMIST: PRESET_DEMIST,
    HEATER_MODE_DRY: PRESET_DRY,
    HEATER_MODE_GENTLE_WIND: PRESET_GENTLE_WIND,
}

PRESET_TO_MODE: Final = {v: k for k, v in MODE_TO_PRESET.items()}

_FAN_ONLY_WIND_GEARS: Final = frozenset(
    {HEATER_WIND_GEAR_NATURE_STRONG, HEATER_WIND_GEAR_NATURE_WEAK}
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LiproConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Lipro climate entities."""
    add_entry_entities(
        entry,
        async_add_entities,
        entity_builder=lambda coordinator: create_platform_entities(
            coordinator,
            device_filter=lambda d: device_supports_platform(d, "climate"),
            entity_factory=LiproHeater,
        ),
    )


class LiproHeater(LiproEntity, ClimateEntity):
    """Representation of a Lipro bathroom heater (浴霸)."""

    _attr_hvac_modes = [  # noqa: RUF012
        HVACMode.OFF,
        HVACMode.HEAT,
        HVACMode.FAN_ONLY,
        HVACMode.DRY,
    ]
    _attr_supported_features = (
        ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_preset_modes = PRESET_MODES
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = float(HEATER_MIN_TEMP_CELSIUS)
    _attr_max_temp = float(HEATER_MAX_TEMP_CELSIUS)
    _attr_target_temperature_step = 1.0
    _attr_translation_key = "heater"
    _attr_name = None  # Use device name (heater is the primary entity)

    @property
    def current_temperature(self) -> float | None:
        """Return indoor ambient temperature reported by the heater."""
        return self.device.state.heater_current_temperature

    @property
    def target_temperature(self) -> float | None:
        """Return target heating temperature (30..45 C)."""
        return float(self.device.state.heater_target_temperature)

    @property
    def hvac_mode(self) -> HVACMode:
        """Return current HVAC mode (defaults to HEAT when on without DRY/FAN_ONLY)."""
        if not self.device.state.heater_is_on:
            return HVACMode.OFF
        if self.device.state.heater_mode == HEATER_MODE_DRY:
            return HVACMode.DRY
        if self.device.state.wind_gear in _FAN_ONLY_WIND_GEARS:
            return HVACMode.FAN_ONLY
        return HVACMode.HEAT

    @property
    def preset_mode(self) -> str | None:
        """Return current preset mode."""
        mode = self.device.state.heater_mode
        return MODE_TO_PRESET.get(mode)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set HVAC mode via official PENETRATE heater protocol."""
        if hvac_mode == HVACMode.OFF:
            await self.async_penetrate_state(
                {PROP_HEATER_SWITCH_STATE: "0"},
                optimistic_state={
                    PROP_HEATER_SWITCH_STATE: "0",
                    PROP_HEATER_MODE_STATE: HEATER_MODE_DEFAULT,
                },
            )
            return

        if hvac_mode == HVACMode.DRY:
            await self.async_penetrate_state(
                {PROP_HEATER_SET_MODE: HEATER_MODE_DRY},
                optimistic_state={
                    PROP_HEATER_MODE_STATE: HEATER_MODE_DRY,
                    PROP_HEATER_SWITCH_STATE: "1",
                },
            )
            return

        if hvac_mode == HVACMode.FAN_ONLY:
            packed = pack_heater_air_out(
                HEATER_WIND_GEAR_NATURE_STRONG,
                self.device.state.heater_target_temperature,
            )
            await self.async_penetrate_state(
                {PROP_HEATER_AIR_OUT: packed},
                optimistic_state={
                    PROP_HEATER_AIR_OUT: packed,
                    PROP_HEATER_SWITCH_STATE: "1",
                    PROP_HEATER_MODE_STATE: HEATER_MODE_DEFAULT,
                },
            )
            return

        if hvac_mode == HVACMode.HEAT:
            packed = pack_heater_air_out(
                HEATER_WIND_GEAR_HOT_STRONG,
                self.device.state.heater_target_temperature,
            )
            await self.async_penetrate_state(
                {PROP_HEATER_AIR_OUT: packed},
                optimistic_state={
                    PROP_HEATER_AIR_OUT: packed,
                    PROP_HEATER_SWITCH_STATE: "1",
                    PROP_HEATER_MODE_STATE: HEATER_MODE_DEFAULT,
                },
            )
            return

        _LOGGER.warning(
            "Ignoring unsupported HVAC mode '%s' for %s",
            hvac_mode,
            self.device.name,
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set preset mode via PENETRATE ``set_mode``."""
        mode = PRESET_TO_MODE.get(preset_mode)
        if mode is None:
            _LOGGER.warning(
                "Ignoring unsupported preset mode '%s' for %s",
                preset_mode,
                self.device.name,
            )
            return
        optimistic: dict[str, object] = {PROP_HEATER_MODE_STATE: mode}
        if mode != HEATER_MODE_DEFAULT:
            optimistic[PROP_HEATER_SWITCH_STATE] = "1"
        await self.async_penetrate_state(
            {PROP_HEATER_SET_MODE: mode},
            optimistic_state=optimistic,
        )

    async def async_set_temperature(self, **kwargs: object) -> None:
        """Set target heating temperature (30..45 C) and optional HVAC mode."""
        raw_hvac_mode = kwargs.get(ATTR_HVAC_MODE)
        requested_mode: HVACMode | None = None
        if isinstance(raw_hvac_mode, HVACMode):
            requested_mode = raw_hvac_mode
        elif isinstance(raw_hvac_mode, str):
            try:
                requested_mode = HVACMode(raw_hvac_mode)
            except ValueError:
                _LOGGER.warning(
                    "Ignoring unsupported HVAC mode '%s' for %s",
                    raw_hvac_mode,
                    self.device.name,
                )
                requested_mode = None

        if requested_mode == HVACMode.OFF:
            await self.async_set_hvac_mode(HVACMode.OFF)
            return

        raw_temp = kwargs.get(ATTR_TEMPERATURE)
        if (
            isinstance(raw_temp, (int, float))
            and not isinstance(raw_temp, bool)
            and math.isfinite(raw_temp)
        ):
            if requested_mode == HVACMode.FAN_ONLY:
                packed = pack_heater_air_out(
                    HEATER_WIND_GEAR_NATURE_STRONG,
                    clamp_heater_hot_temp(raw_temp),
                )
                await self.async_penetrate_state(
                    {PROP_HEATER_AIR_OUT: packed},
                    optimistic_state={
                        PROP_HEATER_AIR_OUT: packed,
                        PROP_HEATER_SWITCH_STATE: "1",
                        PROP_HEATER_MODE_STATE: HEATER_MODE_DEFAULT,
                    },
                )
                return

            heater_cap = self.device.state.heater_cap
            needs_heat_mode_switch = (
                requested_mode == HVACMode.HEAT
                and supports_direct_hot_temp(heater_cap)
                and self.hvac_mode != HVACMode.HEAT
            )
            wire_props, optimistic_props = build_heater_hot_temp_command(
                raw_temp,
                heater_cap=heater_cap,
            )
            await self.async_penetrate_state(
                wire_props,
                optimistic_state=optimistic_props,
            )
            if requested_mode is not None and (
                requested_mode == HVACMode.DRY or needs_heat_mode_switch
            ):
                await self.async_set_hvac_mode(requested_mode)
            return

        if requested_mode is not None:
            await self.async_set_hvac_mode(requested_mode)

    async def async_turn_on(self) -> None:
        """Turn on the heater."""
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        """Turn off the heater."""
        await self.async_set_hvac_mode(HVACMode.OFF)
