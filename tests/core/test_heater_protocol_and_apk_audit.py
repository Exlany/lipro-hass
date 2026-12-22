"""Tests for APK-verified heater protocol, bit-packing, routing, and audit fixes."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.lipro.const.categories import (
    DeviceCategory,
    resolve_device_category,
)
from custom_components.lipro.const.device_types import DEFAULT_WIRE_DEVICE_TYPE
from custom_components.lipro.core.command.dispatch import (
    CommandRoute,
    plan_command_dispatch,
)
from custom_components.lipro.core.coordinator.runtime.command.builder import (
    CommandBuilder,
)
from custom_components.lipro.core.device.heater_codec import (
    build_heater_hot_temp_command,
    pack_heater_air_out,
    pack_heater_light_state,
    pack_heater_sway,
    parse_heater_float,
    unpack_heater_air_out,
    unpack_heater_light_state,
    unpack_heater_sway,
)
from custom_components.lipro.core.device.profile import resolve_device_type_hex
from custom_components.lipro.core.protocol.boundary.mqtt_decoder import (
    decode_mqtt_properties_payload,
)
from custom_components.lipro.sensor import LiproHeaterTemperatureSensor


class TestHeaterCodec:
    """Tests for heater bit-packing and command builders."""

    def test_air_out_round_trip_and_clamping(self) -> None:
        packed = pack_heater_air_out(3, 38)
        assert packed == (3 << 8) | 38
        assert unpack_heater_air_out(packed) == (3, 38)
        # Clamp out-of-range temperatures to 30..45 C
        assert unpack_heater_air_out(pack_heater_air_out(1, 10)) == (1, 30)
        assert unpack_heater_air_out(pack_heater_air_out(2, 60)) == (2, 45)

    def test_light_state_round_trip(self) -> None:
        packed = pack_heater_light_state(2, brightness=80, fade_state=True)
        assert packed == (2 << 16) | (80 << 8) | 1
        assert unpack_heater_light_state(packed) == (2, 80, True)

    def test_sway_round_trip(self) -> None:
        packed = pack_heater_sway(1, degree=90)
        assert packed == (1 << 8) | 90
        assert unpack_heater_sway(packed) == (1, 90)

    def test_hot_temp_command_builder(self) -> None:
        wire_direct, opt_direct = build_heater_hot_temp_command(41.6, heater_cap=8)
        assert wire_direct == {"hotTemp": "42"}
        assert opt_direct == {"hotTemp": "42"}

        wire_fallback, opt_fallback = build_heater_hot_temp_command(39.2, heater_cap=0)
        expected_packed = str((3 << 8) | 39)
        assert wire_fallback == {"air_out": expected_packed}
        assert opt_fallback == {
            "air_out": expected_packed,
            "mode": "0",
            "switch_state": "1",
        }

    def test_ambient_temperature_parser(self) -> None:
        assert parse_heater_float("24.5") == 24.5
        assert parse_heater_float(26) == 26.0
        assert parse_heater_float(None) is None
        assert parse_heater_float("invalid") is None
        assert parse_heater_float("nan") is None
        assert parse_heater_float("inf") is None
        assert parse_heater_float(float("-inf")) is None

    def test_codec_bounds_and_negative_guards(self) -> None:
        # Out-of-range wind_gear, light_mode, sway, and negative unpack inputs
        assert unpack_heater_air_out(pack_heater_air_out(-2, 35)) == (0, 35)
        assert unpack_heater_air_out(pack_heater_air_out(99, 35)) == (5, 35)
        assert unpack_heater_air_out(-1) == (0, 0)
        assert unpack_heater_light_state(
            pack_heater_light_state(-1, brightness=150, fade_state=True)
        ) == (0, 100, True)
        assert unpack_heater_light_state(
            pack_heater_light_state(9, brightness=-10, fade_state=False)
        ) == (2, 0, False)
        assert unpack_heater_light_state(-5) == (0, 0, False)
        assert unpack_heater_sway(pack_heater_sway(-1, degree=300)) == (0, 255)
        assert unpack_heater_sway(pack_heater_sway(500, degree=-10)) == (255, 0)
        assert unpack_heater_sway(-1) == (0, 0)
        assert parse_heater_float(10**400) is None

    def test_heater_target_temperature_precedence_and_light_brightness(
        self, make_device
    ) -> None:
        # When heaterCap & 8 == 0, air_out takes precedence over stale hotTemp
        legacy = make_device(
            "heater",
            properties={
                "heaterCap": "0",
                "hotTemp": "44",
                "air_out": str(pack_heater_air_out(3, 36)),
            },
        )
        assert legacy.state.heater_target_temperature == 36.0

        # When heaterCap & 8 != 0, hotTemp takes precedence over air_out
        direct = make_device(
            "heater",
            properties={
                "heaterCap": "8",
                "hotTemp": "41",
                "air_out": str(pack_heater_air_out(3, 36)),
            },
        )
        assert direct.state.heater_target_temperature == 41.0

        # Packed light_state brightness takes precedence over legacy brightness
        light_dev = make_device(
            "heater",
            properties={
                "brightness": "20",
                "light_state": str(
                    pack_heater_light_state(1, brightness=75, fade_state=False)
                ),
            },
        )
        assert light_dev.state.heater_light_brightness == 75

        # Negative light_state sentinel falls back to explicit brightness
        sentinel_dev = make_device(
            "heater",
            properties={"brightness": "40", "light_state": "-1"},
        )
        assert sentinel_dev.state.heater_light_brightness == 40

    def test_heater_is_on_ignores_blank_and_unparseable_switch_state(
        self, make_device
    ) -> None:
        device = make_device(
            "heater",
            properties={"switch_state": "  ", "mode": "1"},
        )
        assert device.state.heater_is_on is True
        unparseable = make_device(
            "heater",
            properties={"switch_state": "unknown", "mode": "2"},
        )
        assert unparseable.state.heater_is_on is True
        off_device = make_device(
            "heater",
            properties={"switch_state": "", "mode": "0"},
        )
        assert off_device.state.heater_is_on is False
        # Corrupt out-of-range wind_gear byte does not report heater as on
        corrupt_gear = make_device(
            "heater",
            properties={"air_out": str((255 << 8) | 35)},
        )
        assert corrupt_gear.state.wind_gear == 0
        assert corrupt_gear.state.heater_is_on is False


class TestHeaterCategoryWireHexAndModels:
    """Tests for category decoupling, wire deviceType, and new APK models."""

    def test_heater_uses_ff000001_on_wire_without_light_collision(
        self, make_device
    ) -> None:
        device = make_device("heater", iot_name="E3U1")
        assert (
            resolve_device_category(
                physical_model=device.physical_model,
                iot_name=device.iot_name,
                device_type=device.device_type,
                device_type_hex=device.device_type_hex,
            )
            == DeviceCategory.HEATER
        )
        assert (
            resolve_device_type_hex(
                device_type=device.device_type,
                iot_name=device.iot_name,
                physical_model=device.physical_model,
            )
            == DEFAULT_WIRE_DEVICE_TYPE
        )
        assert device.device_type_hex == DEFAULT_WIRE_DEVICE_TYPE
        assert device.capabilities.is_heater is True
        assert device.capabilities.is_light is False

    @pytest.mark.parametrize(
        ("iot_name", "expected_category"),
        [
            ("E5U1", DeviceCategory.HEATER),
            ("e5u1", DeviceCategory.HEATER),
            ("25X1", DeviceCategory.LIGHT),
            ("25M1", DeviceCategory.LIGHT),
        ],
    )
    def test_apk_catalog_models(
        self, iot_name: str, expected_category: DeviceCategory
    ) -> None:
        assert (
            resolve_device_category(
                physical_model=None,
                iot_name=iot_name,
                device_type=None,
                device_type_hex="ff000001",
            )
            == expected_category
        )


class TestHeaterMeshDirectRouting:
    """Tests for single-member Mesh heater direct command routing."""

    def test_single_member_mesh_heater_routes_direct(self, make_device) -> None:
        member_id = "03ab112233445566"
        device = make_device(
            "heater",
            serial="mesh_group_101",
            iot_name="E3U1",
            is_group=True,
            extra_data={"group_member_ids": [member_id]},
        )
        plan = plan_command_dispatch(
            device,
            "PENETRATE",
            [{"key": "switch_state", "value": "0"}],
            member_id,
        )
        assert plan.route == CommandRoute.DEVICE_DIRECT
        assert plan.member_fallback_id == member_id

        # Auto-resolves single-member Mesh heater even when fallback_device_id is None
        plan_auto = plan_command_dispatch(
            device,
            "PENETRATE",
            [{"key": "switch_state", "value": "0"}],
            None,
        )
        assert plan_auto.route == CommandRoute.DEVICE_DIRECT
        assert plan_auto.member_fallback_id == member_id

    def test_multi_member_mesh_group_stays_group_route(self, make_device) -> None:
        device = make_device(
            "heater",
            serial="mesh_group_102",
            iot_name="E3U1",
            is_group=True,
            extra_data={"group_member_ids": ["03ab112233445566", "03ab665544332211"]},
        )
        plan = plan_command_dispatch(
            device,
            "PENETRATE",
            [{"key": "switch_state", "value": "0"}],
            "03ab112233445566",
        )
        assert plan.route == CommandRoute.GROUP_DIRECT
        assert plan.member_fallback_id is None


class TestAuditFixes:
    """Tests for MQTT heater decoding, curtain STOPPED state, sensor, and refresh policy."""

    def test_mqtt_decoder_extracts_heater_property_group(self) -> None:
        payload = {
            "data": {
                "iotDeviceId": "heater_1",
                "heater": {"switch_state": "1", "temperture": "25.5"},
            }
        }
        result = decode_mqtt_properties_payload(payload)
        assert result.canonical["switch_state"] == "1"
        assert result.canonical["temperture"] == "25.5"

    def test_curtain_state_3_is_stopped_not_moving(self, make_device) -> None:
        opening = make_device("curtain", properties={"state": "1"})
        closing = make_device("curtain", properties={"state": "2"})
        stopped = make_device("curtain", properties={"state": "3"})
        assert opening.state.is_moving is True
        assert closing.state.is_moving is True
        assert stopped.state.is_moving is False

    def test_heater_temperature_sensor_reads_temperture_not_color_temp(
        self, mock_coordinator, make_device
    ) -> None:
        device = make_device(
            "heater",
            properties={"temperture": "23.5", "temperature": "4000"},
        )
        mock_coordinator.get_device = MagicMock(return_value=device)
        sensor = LiproHeaterTemperatureSensor(mock_coordinator, device)
        assert sensor.native_value == 23.5

        device_no_ambient = make_device("heater", properties={"temperature": "4000"})
        mock_coordinator.get_device = MagicMock(return_value=device_no_ambient)
        sensor_none = LiproHeaterTemperatureSensor(mock_coordinator, device_no_ambient)
        assert sensor_none.native_value is None

    def test_command_builder_skip_refresh_requires_all_props_matched(self) -> None:
        builder = CommandBuilder()
        assert (
            builder.should_skip_immediate_refresh(
                command="CHANGE_STATE",
                properties=[{"key": "brightness", "value": "80"}],
            )
            is True
        )
        assert (
            builder.should_skip_immediate_refresh(
                command="CHANGE_STATE",
                properties=[
                    {"key": "brightness", "value": "80"},
                    {"key": "powerState", "value": "1"},
                ],
            )
            is False
        )
        assert (
            builder.should_skip_immediate_refresh(
                command="PENETRATE",
                properties=[{"key": "hotTemp", "value": "38"}],
            )
            is True
        )
        assert (
            builder.should_skip_immediate_refresh(
                command="PENETRATE",
                properties=[{"key": "air_out", "value": "806"}],
            )
            is False
        )
        assert (
            builder.should_skip_immediate_refresh(
                command="PENETRATE",
                properties=[{"key": "switch_state", "value": "0"}],
            )
            is False
        )

    def test_resolve_device_category_normalization_and_bool_guard(self) -> None:
        assert (
            resolve_device_category(
                physical_model=None,
                iot_name="  e3u1 ",
                device_type=True,
                device_type_hex=" FF000001 ",
            )
            == DeviceCategory.HEATER
        )
        assert (
            resolve_device_category(
                physical_model="  HEATER ",
                iot_name="",
                device_type=True,
                device_type_hex=" FF000001 ",
            )
            == DeviceCategory.HEATER
        )
