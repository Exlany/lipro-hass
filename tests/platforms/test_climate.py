"""Tests for Lipro climate platform."""

from __future__ import annotations

import pytest


class TestLiproHeaterState:
    """Tests for heater state properties."""

    def test_heater_is_on(self, make_device):
        """Test heater is on."""
        device = make_device("heater", properties={"switch_state": "1"})
        assert device.heater_is_on is True

    def test_heater_is_off(self, make_device):
        """Test heater is off."""
        device = make_device("heater", properties={"switch_state": "0"})
        assert device.heater_is_on is False

    def test_heater_default_off(self, make_device):
        """Test heater default is off."""
        device = make_device("heater")
        assert device.heater_is_on is False

    def test_heater_mode(self, make_device):
        """Test heater mode property."""
        device = make_device("heater", properties={"mode": "2"})
        assert device.heater_mode == 2

    def test_heater_mode_default(self, make_device):
        """Test heater mode default is 0."""
        device = make_device("heater")
        assert device.heater_mode == 0

    def test_is_heater(self, make_device):
        """Test device is identified as heater."""
        device = make_device("heater")
        assert device.is_heater is True
        assert device.device_type_hex == "ff000001"


class TestLiproHeaterHvacMode:
    """Tests for heater HVAC mode logic."""

    def test_hvac_mode_heat(self, make_device, mock_coordinator):
        """Test HVAC mode is HEAT when heater is on."""
        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"switch_state": "1"})
        heater = LiproHeater(mock_coordinator, device)
        assert heater.hvac_mode.value == "heat"

    def test_hvac_mode_off(self, make_device, mock_coordinator):
        """Test HVAC mode is OFF when heater is off."""
        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"switch_state": "0"})
        heater = LiproHeater(mock_coordinator, device)
        assert heater.hvac_mode.value == "off"

    def test_hvac_mode_dry(self, make_device, mock_coordinator):
        """Test HVAC mode is DRY when heater is on in dry mode."""
        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"switch_state": "1", "mode": "2"})
        heater = LiproHeater(mock_coordinator, device)
        assert heater.hvac_mode.value == "dry"

    def test_hvac_mode_fan_only(self, make_device, mock_coordinator):
        """Test HVAC mode is FAN_ONLY when heater wind gear is natural wind."""
        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out

        device = make_device(
            "heater",
            properties={
                "switch_state": "1",
                "air_out": str(pack_heater_air_out(4, 30)),
            },
        )
        heater = LiproHeater(mock_coordinator, device)
        assert heater.hvac_mode.value == "fan_only"

    def test_current_and_target_temperature(self, make_device, mock_coordinator):
        """Test heater exposes ambient temperture and target hotTemp."""
        from custom_components.lipro.climate import LiproHeater

        device = make_device(
            "heater",
            properties={"temperture": "24.5", "hotTemp": "38"},
        )
        heater = LiproHeater(mock_coordinator, device)
        assert heater.current_temperature == 24.5
        assert heater.target_temperature == 38.0


class TestLiproHeaterTranslationKey:
    """Tests for heater translation_key (icons managed via icons.json)."""

    def test_translation_key(self, make_device, mock_coordinator):
        """Test translation_key is set for icons.json mapping."""
        from custom_components.lipro.climate import LiproHeater

        assert LiproHeater.__dict__["__attr_translation_key"] == "heater"


class TestLiproHeaterPresetModes:
    """Tests for heater preset mode mappings."""

    def test_mode_to_preset_mapping(self):
        """Test MODE_TO_PRESET mapping from real source."""
        from custom_components.lipro.climate import MODE_TO_PRESET
        from custom_components.lipro.const.properties import (
            HEATER_MODE_DEFAULT,
            HEATER_MODE_DEMIST,
            HEATER_MODE_DRY,
            HEATER_MODE_GENTLE_WIND,
        )

        assert MODE_TO_PRESET[HEATER_MODE_DEFAULT] == "default"
        assert MODE_TO_PRESET[HEATER_MODE_DEMIST] == "demist"
        assert MODE_TO_PRESET[HEATER_MODE_DRY] == "dry"
        assert MODE_TO_PRESET[HEATER_MODE_GENTLE_WIND] == "gentle_wind"

    def test_preset_to_mode_mapping(self):
        """Test PRESET_TO_MODE mapping from real source."""
        from custom_components.lipro.climate import PRESET_TO_MODE
        from custom_components.lipro.const.properties import (
            HEATER_MODE_DEFAULT,
            HEATER_MODE_DEMIST,
            HEATER_MODE_DRY,
            HEATER_MODE_GENTLE_WIND,
        )

        assert PRESET_TO_MODE["default"] == HEATER_MODE_DEFAULT
        assert PRESET_TO_MODE["demist"] == HEATER_MODE_DEMIST
        assert PRESET_TO_MODE["dry"] == HEATER_MODE_DRY
        assert PRESET_TO_MODE["gentle_wind"] == HEATER_MODE_GENTLE_WIND

    def test_bidirectional_consistency(self):
        """Test MODE_TO_PRESET and PRESET_TO_MODE are consistent."""
        from custom_components.lipro.climate import MODE_TO_PRESET, PRESET_TO_MODE

        for mode, preset in MODE_TO_PRESET.items():
            assert PRESET_TO_MODE[preset] == mode

    def test_preset_modes_list(self):
        """Test all preset modes are defined in real source."""
        from custom_components.lipro.climate import PRESET_MODES

        assert len(PRESET_MODES) == 4
        assert "default" in PRESET_MODES
        assert "demist" in PRESET_MODES
        assert "dry" in PRESET_MODES
        assert "gentle_wind" in PRESET_MODES


class TestLiproHeaterConstants:
    """Tests for heater-related constants."""

    def test_heater_mode_constants(self):
        """Test heater mode constants."""
        from custom_components.lipro.const.properties import (
            HEATER_MODE_DEFAULT,
            HEATER_MODE_DEMIST,
            HEATER_MODE_DRY,
            HEATER_MODE_GENTLE_WIND,
        )

        assert HEATER_MODE_DEFAULT == 0
        assert HEATER_MODE_DEMIST == 1
        assert HEATER_MODE_DRY == 2
        assert HEATER_MODE_GENTLE_WIND == 3

    def test_property_constants(self):
        """Test heater wire property constants."""
        from custom_components.lipro.const.properties import (
            CMD_PENETRATE,
            PROP_HEATER_AIR_OUT,
            PROP_HEATER_MODE_STATE,
            PROP_HEATER_SET_MODE,
            PROP_HEATER_SWITCH_STATE,
        )

        assert CMD_PENETRATE == "PENETRATE"
        assert PROP_HEATER_SWITCH_STATE == "switch_state"
        assert PROP_HEATER_AIR_OUT == "air_out"
        assert PROP_HEATER_MODE_STATE == "mode"
        assert PROP_HEATER_SET_MODE == "set_mode"


class TestLiproHeaterEntityCommands:
    """Tests for LiproHeater entity command methods."""

    @pytest.mark.asyncio
    async def test_set_hvac_mode_heat(self, mock_coordinator, make_device):
        """Test async_set_hvac_mode(HEAT) sends PENETRATE air_out with hot strong wind."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out
        from homeassistant.components.climate.const import HVACMode

        device = make_device(
            "heater", properties={"switch_state": "0", "hotTemp": "38"}
        )
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_hvac_mode(HVACMode.HEAT)

        expected_air_out = str(pack_heater_air_out(1, 38))
        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "air_out", "value": expected_air_out}],
        )
        assert device.properties["switch_state"] == "1"
        assert device.properties["air_out"] == expected_air_out

    @pytest.mark.asyncio
    async def test_set_hvac_mode_fan_only(self, mock_coordinator, make_device):
        """Test async_set_hvac_mode(FAN_ONLY) sends PENETRATE air_out with natural strong wind."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out
        from homeassistant.components.climate.const import HVACMode

        device = make_device(
            "heater", properties={"switch_state": "0", "hotTemp": "35"}
        )
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_hvac_mode(HVACMode.FAN_ONLY)

        expected_air_out = str(pack_heater_air_out(4, 35))
        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "air_out", "value": expected_air_out}],
        )
        assert device.properties["switch_state"] == "1"

    @pytest.mark.asyncio
    async def test_set_hvac_mode_dry(self, mock_coordinator, make_device):
        """Test async_set_hvac_mode(DRY) sends PENETRATE set_mode=2."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from homeassistant.components.climate.const import HVACMode

        device = make_device("heater", properties={"switch_state": "0"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_hvac_mode(HVACMode.DRY)

        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "set_mode", "value": "2"}],
        )
        assert device.properties["mode"] == "2"
        assert device.properties["switch_state"] == "1"

    @pytest.mark.asyncio
    async def test_set_hvac_mode_off(self, mock_coordinator, make_device):
        """Test async_set_hvac_mode(OFF) sends PENETRATE switch_state=0."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from homeassistant.components.climate.const import HVACMode

        device = make_device("heater", properties={"switch_state": "1"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_hvac_mode(HVACMode.OFF)

        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "switch_state", "value": "0"}],
        )

    @pytest.mark.asyncio
    async def test_set_preset_mode(self, mock_coordinator, make_device):
        """Test async_set_preset_mode sends PENETRATE with set_mode."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.const.properties import HEATER_MODE_DRY

        device = make_device("heater", properties={"switch_state": "1"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_preset_mode("dry")

        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "set_mode", "value": str(HEATER_MODE_DRY)}],
        )
        assert device.properties["mode"] == str(HEATER_MODE_DRY)

    @pytest.mark.asyncio
    async def test_set_invalid_preset_mode_is_ignored(
        self, mock_coordinator, make_device
    ) -> None:
        """Unsupported preset should not dispatch a default heater mode."""
        from unittest.mock import MagicMock

        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"switch_state": "1"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        await heater.async_set_preset_mode("invalid")

        mock_coordinator.async_send_command.assert_not_called()

    @pytest.mark.asyncio
    async def test_set_temperature_direct_when_heater_cap_bit3_set(
        self, mock_coordinator, make_device
    ) -> None:
        """Test async_set_temperature writes hotTemp directly when heaterCap & 8."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from homeassistant.const import ATTR_TEMPERATURE

        device = make_device(
            "heater", properties={"switch_state": "1", "heaterCap": "8"}
        )
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_temperature(**{ATTR_TEMPERATURE: 42})

        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "hotTemp", "value": "42"}],
        )
        assert device.properties["hotTemp"] == "42"

    @pytest.mark.asyncio
    async def test_set_temperature_fallback_air_out_when_heater_cap_missing(
        self, mock_coordinator, make_device
    ) -> None:
        """Test async_set_temperature falls back to packed air_out without heaterCap & 8."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out
        from homeassistant.const import ATTR_TEMPERATURE

        device = make_device("heater", properties={"switch_state": "1"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_temperature(**{ATTR_TEMPERATURE: 40})

        expected_air_out = str(pack_heater_air_out(3, 40))
        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "air_out", "value": expected_air_out}],
        )
        assert device.properties["air_out"] == expected_air_out
        assert device.state.heater_target_temperature == 40

    @pytest.mark.asyncio
    async def test_set_temperature_with_fan_only_and_heat_hvac_mode(
        self, mock_coordinator, make_device
    ):
        """Test async_set_temperature honors ATTR_HVAC_MODE cleanly."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out
        from homeassistant.components.climate.const import ATTR_HVAC_MODE, HVACMode
        from homeassistant.const import ATTR_TEMPERATURE

        device = make_device(
            "heater", properties={"switch_state": "0", "heaterCap": "8"}
        )
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_temperature(
                **{ATTR_TEMPERATURE: 37, ATTR_HVAC_MODE: HVACMode.FAN_ONLY}
            )

        expected_fan_air_out = str(pack_heater_air_out(4, 37))
        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "air_out", "value": expected_fan_air_out}],
        )
        assert heater.hvac_mode == HVACMode.FAN_ONLY

        mock_coordinator.async_send_command.reset_mock()
        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_temperature(
                **{ATTR_TEMPERATURE: 42, ATTR_HVAC_MODE: HVACMode.HEAT}
            )

        assert mock_coordinator.async_send_command.call_count == 2
        heater_after = LiproHeater(mock_coordinator, device)
        assert heater_after.hvac_mode == HVACMode.HEAT
        assert device.state.heater_target_temperature == 42

    @pytest.mark.asyncio
    async def test_turn_on_delegates_to_set_hvac_mode(
        self, mock_coordinator, make_device
    ):
        """Test async_turn_on delegates to async_set_hvac_mode(HEAT)."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.core.device.heater_codec import pack_heater_air_out

        device = make_device("heater", properties={"switch_state": "0"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_turn_on()

        expected_air_out = str(pack_heater_air_out(1, 30))
        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "air_out", "value": expected_air_out}],
        )

    @pytest.mark.asyncio
    async def test_turn_off_delegates_to_set_hvac_mode(
        self, mock_coordinator, make_device
    ):
        """Test async_turn_off delegates to async_set_hvac_mode(OFF)."""
        from unittest.mock import MagicMock, patch

        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"switch_state": "1"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        with patch.object(heater, "async_write_ha_state"):
            await heater.async_turn_off()

        mock_coordinator.async_send_command.assert_called_once_with(
            device,
            "PENETRATE",
            [{"key": "switch_state", "value": "0"}],
        )

    def test_preset_mode_property(self, mock_coordinator, make_device):
        """Test preset_mode returns correct preset for current heater mode."""
        from unittest.mock import MagicMock

        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"mode": "2"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        assert heater.preset_mode == "dry"

    def test_preset_mode_unknown_mode_returns_none(self, mock_coordinator, make_device):
        """Unknown heater mode should not masquerade as a supported preset."""
        from unittest.mock import MagicMock

        from custom_components.lipro.climate import LiproHeater

        device = make_device("heater", properties={"mode": "99"})
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)

        assert heater.preset_mode is None
