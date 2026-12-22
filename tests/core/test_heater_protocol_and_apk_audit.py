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
    clamp_heater_hot_temp,
    normalize_heater_hot_temp,
    pack_heater_air_out,
    pack_heater_light_state,
    pack_heater_sway,
    parse_heater_float,
    parse_heater_int,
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
        # Blank physical_model falls through to device_type integer, then hex, then UNKNOWN
        assert (
            resolve_device_category(
                physical_model="   ",
                iot_name="",
                device_type=7,
                device_type_hex="ff000001",
            )
            == DeviceCategory.HEATER
        )
        assert (
            resolve_device_category(
                physical_model=None,
                iot_name="",
                device_type=None,
                device_type_hex="ff000002",
            )
            == DeviceCategory.CURTAIN
        )
        assert resolve_device_category() == DeviceCategory.UNKNOWN

    def test_heater_codec_parser_and_normalizer_branches(self) -> None:
        assert parse_heater_int(None) is None
        assert parse_heater_int(True) is None
        assert parse_heater_int(12.0) == 12
        assert parse_heater_int(12.5) is None
        assert parse_heater_int("   ") is None
        assert parse_heater_int("15.0") == 15
        assert parse_heater_int("15.5") is None
        assert parse_heater_int("not-a-num") is None
        assert parse_heater_int(object()) is None

        assert parse_heater_float("  ") is None
        assert parse_heater_float(object()) is None

        assert normalize_heater_hot_temp(None) == 30
        assert normalize_heater_hot_temp(38) == 38
        assert normalize_heater_hot_temp(99) == 30
        assert clamp_heater_hot_temp(float("nan")) == 30
        assert clamp_heater_hot_temp(float("inf")) == 30

    def test_state_accessors_edge_branches(self, make_device) -> None:
        # Curtain moving with non-numeric / bool token and None
        assert make_device("curtain", properties={}).state.is_moving is False
        assert (
            make_device("curtain", properties={"state": "true"}).state.is_moving is True
        )
        assert (
            make_device("curtain", properties={"state": "false"}).state.is_moving
            is False
        )
        # Explicit bool / int switch_state
        assert (
            make_device("heater", properties={"switch_state": True}).state.heater_is_on
            is True
        )
        assert (
            make_device("heater", properties={"switch_state": False}).state.heater_is_on
            is False
        )
        assert (
            make_device("heater", properties={"switch_state": 1}).state.heater_is_on
            is True
        )
        assert (
            make_device("heater", properties={"switch_state": 0}).state.heater_is_on
            is False
        )
        assert (
            make_device("heater", properties={"switch_state": "off"}).state.heater_is_on
            is False
        )
        # Missing brightness fallback & wind_direction_degree
        assert make_device("heater", properties={}).state.heater_light_brightness == 100
        assert (
            make_device(
                "heater", properties={"sway": str(pack_heater_sway(1, degree=45))}
            ).state.wind_direction_degree
            == 45
        )
        assert make_device("heater", properties={}).state.wind_direction_degree == 0

    @pytest.mark.asyncio
    async def test_heater_packed_selects_and_climate_edge_branches(
        self, mock_coordinator, make_device
    ) -> None:
        from unittest.mock import patch

        from custom_components.lipro.climate import LiproHeater
        from custom_components.lipro.select import (
            LiproHeaterLightModeSelect,
            LiproHeaterWindDirectionSelect,
        )
        from homeassistant.components.climate.const import ATTR_HVAC_MODE, HVACMode
        from homeassistant.const import ATTR_TEMPERATURE

        device = make_device(
            "heater",
            properties={
                "switch_state": "1",
                "sway": str(pack_heater_sway(1, degree=60)),
                "light_state": str(
                    pack_heater_light_state(1, brightness=0, fade_state=True)
                ),
            },
        )
        mock_coordinator.get_device = MagicMock(return_value=device)

        wind_select = LiproHeaterWindDirectionSelect(mock_coordinator, device)
        assert wind_select.current_option == "auto"
        with patch.object(wind_select, "async_write_ha_state"):
            await wind_select.async_select_option("invalid")
            await wind_select.async_select_option("fixed")
        assert mock_coordinator.async_send_command.call_count == 1

        light_select = LiproHeaterLightModeSelect(mock_coordinator, device)
        assert light_select.current_option == "main"
        with patch.object(light_select, "async_write_ha_state"):
            await light_select.async_select_option("invalid")
            await light_select.async_select_option("night")
        assert mock_coordinator.async_send_command.call_count == 2

        # Missing & unparseable packed property snapshots
        empty_dev = make_device("heater", properties={"sway": "bad"})
        mock_coordinator.get_device = MagicMock(return_value=empty_dev)
        assert (
            LiproHeaterWindDirectionSelect(mock_coordinator, empty_dev).current_option
            is None
        )
        assert (
            LiproHeaterLightModeSelect(mock_coordinator, empty_dev).current_option
            is None
        )

        # Climate unsupported mode & OFF / mode-only ATTR_HVAC_MODE branches
        mock_coordinator.get_device = MagicMock(return_value=device)
        heater = LiproHeater(mock_coordinator, device)
        with patch.object(heater, "async_write_ha_state"):
            await heater.async_set_hvac_mode(HVACMode.COOL)
            await heater.async_set_temperature(
                **{ATTR_TEMPERATURE: 35, ATTR_HVAC_MODE: "not_a_mode"}
            )
            await heater.async_set_temperature(**{ATTR_HVAC_MODE: HVACMode.OFF})
            await heater.async_set_temperature(**{ATTR_HVAC_MODE: HVACMode.DRY})
            await heater.async_set_temperature(
                **{ATTR_TEMPERATURE: 35, ATTR_HVAC_MODE: "heat"}
            )

    def test_categories_state_accessors_and_mqtt_decoder_edges(
        self, make_device
    ) -> None:
        from custom_components.lipro.const.categories import (
            DeviceCategory,
            resolve_device_category,
        )
        from custom_components.lipro.core.protocol.boundary import mqtt_decoder

        assert resolve_device_category(physical_model="   ") == DeviceCategory.UNKNOWN
        assert (
            resolve_device_category(device_type_hex="ff000007") == DeviceCategory.HEATER
        )
        assert resolve_device_category() == DeviceCategory.UNKNOWN

        assert make_device("curtain", properties={}).state.is_moving is False
        assert make_device("curtain", properties={"moving": "yes"}).state.is_moving
        assert make_device(
            "heater", properties={"switch_state": True}
        ).state.heater_is_on
        assert not make_device(
            "heater", properties={"switch_state": 0}
        ).state.heater_is_on
        assert make_device("heater", properties={"switch_state": 1}).state.heater_is_on
        assert (
            make_device(
                "heater", properties={"brightness": "50"}
            ).state.heater_light_brightness
            == 50
        )
        assert (
            make_device("heater", properties={}).state.heater_light_fade_state is False
        )
        assert make_device("heater", properties={}).state.wind_direction_mode == 1
        assert make_device("heater", properties={}).state.wind_direction_degree == 0

        assert mqtt_decoder.normalize_mqtt_biz_id(None) is None
        assert mqtt_decoder.normalize_mqtt_biz_id("   ") is None
        assert mqtt_decoder._normalize_device_id(123) is None
        from typing import cast

        from custom_components.lipro.core.api.types import JsonObject

        nested = {"data": {"data": {"data": {"x": 1}}}}
        _, path = mqtt_decoder._select_message_source(cast("JsonObject", nested))
        assert path == "data.data.data"
        assert mqtt_decoder._build_topic_fingerprint(123) == "int"
        assert mqtt_decoder._build_message_envelope_fingerprint("bad") == "str"
        assert (
            mqtt_decoder._build_message_envelope_fingerprint({"foo": "bar"}) == "root"
        )
        assert mqtt_decoder._coerce_message_mapping(memoryview(b'{"a":1}')) == {"a": 1}
        assert mqtt_decoder._coerce_message_mapping(b"\xff\xfe") is None
        assert mqtt_decoder._coerce_message_mapping(" " * 70000) is None
        assert mqtt_decoder._coerce_message_mapping("[]") is None
        assert mqtt_decoder._build_property_fingerprint("bad") == "str"

    def test_sensor_coercion_edges(self) -> None:
        from custom_components.lipro.sensor import LiproOutletEnergySensor, LiproSensor

        assert LiproSensor._coerce_float(None) is None
        assert LiproSensor._coerce_float(True) == 1.0
        assert LiproSensor._coerce_float(12) == 12.0
        assert LiproSensor._coerce_float(" 3.5 ") == 3.5
        assert LiproSensor._coerce_float("   ") is None
        assert LiproSensor._coerce_float("bad") is None
        assert LiproSensor._coerce_float(object()) is None

        assert LiproOutletEnergySensor._safe_energy_value({"v": None}) == 0.0
        assert LiproOutletEnergySensor._safe_energy_value({"v": True}) == 1.0
        assert LiproOutletEnergySensor._safe_energy_value({"v": "   "}) == 0.0
        assert LiproOutletEnergySensor._safe_energy_value({"v": "bad"}) == 0.0
        assert LiproOutletEnergySensor._safe_energy_value({"v": object()}) == 0.0

    @pytest.mark.asyncio
    async def test_select_platform_comprehensive_coverage(
        self, mock_coordinator, make_device
    ) -> None:
        from unittest.mock import AsyncMock, patch

        from custom_components.lipro.select import (
            LiproLightGearSelect,
            LiproMappedPropertySelect,
            _build_device_select_entities,
        )

        # Mapped property select base paths
        class _DummySelect(LiproMappedPropertySelect):
            _property_key = "mode"
            _option_to_value = {"a": 1}  # noqa: RUF012
            _value_to_option = {1: "a"}  # noqa: RUF012
            _entity_suffix = "dummy"

        dev_ok = make_device("heater", properties={"mode": "1"})
        dummy = _DummySelect(mock_coordinator, dev_ok)
        assert dummy._coerce_mapped_value("2") == 2
        assert dummy._get_raw_property_value() == "1"
        assert dummy.current_option == "a"
        assert dummy.extra_state_attributes == {}
        with patch.object(dummy, "async_write_ha_state"):
            await dummy.async_select_option("bad")
            await dummy.async_select_option("a")

        dev_unknown = make_device("heater", properties={"mode": "99"})
        dummy_u = _DummySelect(mock_coordinator, dev_unknown)
        assert dummy_u.current_option is None
        assert dummy_u.current_option is None  # hits dedup branch
        assert dummy_u.extra_state_attributes

        dev_none = make_device("heater", properties={})
        dummy_n = _DummySelect(mock_coordinator, dev_none)
        assert dummy_n.current_option is None

        import json

        # Light gear select paths
        gear_dev = make_device(
            "light",
            properties={
                "brightness": "50",
                "temperature": "20",
                "gearList": json.dumps([{"brightness": 50, "temperature": 20}, "bad"]),
            },
        )
        mock_coordinator.get_device = MagicMock(return_value=gear_dev)
        mock_coordinator.async_request_refresh = AsyncMock()
        mock_coordinator.async_send_command = AsyncMock(return_value=True)
        gear_select = LiproLightGearSelect(mock_coordinator, gear_dev)
        assert gear_select._coerce_int_like("5") == 5
        assert gear_select._extract_gear_values("bad") is None
        assert gear_select._extract_gear_values(
            {"brightness": 50, "temperature": 20}
        ) == (50, 20)
        assert gear_select._iter_valid_gear_presets()
        assert gear_select.options == ["gear_1", "gear_2"]
        assert gear_select.current_option == "gear_1"
        assert gear_select.extra_state_attributes
        with patch.object(gear_select, "async_write_ha_state"):
            await gear_select.async_select_option("invalid")
            await gear_select.async_select_option("gear_3")
            await gear_select.async_select_option("gear_2")
            await gear_select.async_select_option("gear_1")

        empty_light = make_device("light", properties={"gearList": "[]"})
        mock_coordinator.get_device = MagicMock(return_value=empty_light)
        empty_gear_select = LiproLightGearSelect(mock_coordinator, empty_light)
        assert empty_gear_select.current_option is None
        await empty_gear_select.async_select_option("gear_1")

        assert len(_build_device_select_entities(mock_coordinator, dev_ok)) == 2

    def test_heater_cap_flags_light_brightness_and_new_apk_models(self) -> None:
        from custom_components.lipro.const.categories import (
            DeviceCategory,
            resolve_device_category,
        )
        from custom_components.lipro.const.device_types import (
            IOT_NAME_TO_PHYSICAL_MODEL,
        )
        from custom_components.lipro.core.device.heater_codec import (
            HEATER_CAP_DIRECT_BRIGHTNESS,
            HEATER_CAP_DIRECT_HOT_TEMP,
            HEATER_CAP_LIGHT_COLOR_TEMP,
            HEATER_CAP_VENT_PRIVACY_TIP,
            HEATER_CAP_WIND_HEAT_GATE,
            build_heater_light_brightness_command,
            supports_direct_brightness,
            supports_direct_hot_temp,
            supports_light_color_temp,
        )

        assert (
            HEATER_CAP_LIGHT_COLOR_TEMP,
            HEATER_CAP_WIND_HEAT_GATE,
            HEATER_CAP_DIRECT_HOT_TEMP,
            HEATER_CAP_DIRECT_BRIGHTNESS,
            HEATER_CAP_VENT_PRIVACY_TIP,
        ) == (1, 2, 8, 16, 32)

        assert not supports_light_color_temp(0)
        assert not supports_light_color_temp(-1)
        assert supports_light_color_temp(1)
        assert not supports_direct_hot_temp(1)
        assert supports_direct_hot_temp(8)
        assert not supports_direct_brightness(8)
        assert supports_direct_brightness(16)
        assert supports_direct_brightness(1 | 8 | 16)

        # Direct brightness path (cap & 16) with clamping
        wire, opt = build_heater_light_brightness_command(
            0, heater_cap=16, light_mode=1
        )
        assert wire == {"brightness": "1"}
        assert opt == {"brightness": "1"}

        wire, opt = build_heater_light_brightness_command(
            150, heater_cap=16, light_mode=1
        )
        assert wire == {"brightness": "100"}
        assert opt == {"brightness": "100"}

        wire, opt = build_heater_light_brightness_command(
            float("nan"), heater_cap=16, light_mode=1
        )
        assert wire == {"brightness": "1"}
        assert opt == {"brightness": "1"}

        # Packed light_state path (cap & 16 == 0)
        expected_packed = str(
            pack_heater_light_state(1, brightness=64, fade_state=True)
        )
        wire, opt = build_heater_light_brightness_command(
            64, heater_cap=8, light_mode=1, fade_state=True
        )
        assert wire == {"light_state": expected_packed}
        assert opt == {"light_state": expected_packed}

        # Newly verified APK light models from c41.java / um3.java
        for model in ("25b1", "26T1", "26t1", "26X2", "26x2"):
            phy = IOT_NAME_TO_PHYSICAL_MODEL[model]
            assert phy == "light"
            assert resolve_device_category(physical_model=phy) == DeviceCategory.LIGHT

    def test_full_apk_parity_caps_aliases_open_window_and_models(self) -> None:
        from custom_components.lipro.const.categories import (
            DeviceCategory,
            resolve_device_category,
        )
        from custom_components.lipro.const.device_types import (
            IOT_NAME_TO_PHYSICAL_MODEL,
        )
        from custom_components.lipro.const.properties import (
            HEATER_OPEN_WINDOW_DURATION_SECONDS,
            PROP_ADJUST_TRIP,
            PROP_BEEP_SWITCH,
            PROP_BOOT_LED,
            PROP_BRIGHTNESS_DECIMAL,
            PROP_DELETE_TRIP,
            PROP_ECO,
            PROP_HAS_TRIP,
            PROP_HEATER_OPEN_WINDOW,
            PROP_LDR_AUTO_SWITCH,
            PROP_LIGHT_RHYTHM_STATE,
            PROP_MANUAL_START_ENABLE,
            PROP_MANUAL_START_ENABLE_LEGACY,
            PROP_MESH_NODE_COUNT,
            PROP_PRV_CONTACT,
            PROP_SEAT_SWITCH,
            PROP_SWITCH_GEAR_ON_REBOOT,
            PROP_UPPER_LED,
        )
        from custom_components.lipro.core.device.heater_codec import (
            HEATER_CAP_AIR_GESTURE,
            build_heater_open_window_command,
            supports_air_gesture,
            supports_vent_privacy_tip,
            supports_wind_heat_gate,
        )
        from custom_components.lipro.core.utils.property_normalization import (
            normalize_properties,
        )

        # heaterCap bit 2 (4) air gesture + remaining bit helpers
        assert HEATER_CAP_AIR_GESTURE == 4
        assert not supports_air_gesture(0)
        assert not supports_air_gesture(-1)
        assert supports_air_gesture(4)
        assert supports_wind_heat_gate(2)
        assert not supports_wind_heat_gate(4)
        assert supports_vent_privacy_tip(32)
        assert not supports_vent_privacy_tip(16)

        # Open-window ventilation command (sb7.java:325)
        assert HEATER_OPEN_WINDOW_DURATION_SECONDS == 900
        assert build_heater_open_window_command() == (
            {PROP_HEATER_OPEN_WINDOW: "900"},
            {},
        )
        assert build_heater_open_window_command(600) == (
            {PROP_HEATER_OPEN_WINDOW: "600"},
            {},
        )
        assert build_heater_open_window_command(0) == (
            {PROP_HEATER_OPEN_WINDOW: "1"},
            {},
        )

        # Official device alias normalization: fanOnOff/fanOnoff & munualStartEnable
        assert normalize_properties({"fanOnOff": "1"}) == {"fanOnoff": "1"}
        assert normalize_properties({"fanOnOff": "0", "fanOnoff": "1"}) == {
            "fanOnoff": "1"
        }
        assert normalize_properties({PROP_MANUAL_START_ENABLE_LEGACY: "1"}) == {
            PROP_MANUAL_START_ENABLE: "1"
        }
        assert normalize_properties(
            {PROP_MANUAL_START_ENABLE_LEGACY: "0", PROP_MANUAL_START_ENABLE: "1"}
        ) == {PROP_MANUAL_START_ENABLE: "1"}

        # Additional APK property constants sanity check
        assert {
            PROP_BRIGHTNESS_DECIMAL,
            PROP_HAS_TRIP,
            PROP_ADJUST_TRIP,
            PROP_DELETE_TRIP,
            PROP_MESH_NODE_COUNT,
            PROP_LIGHT_RHYTHM_STATE,
            PROP_BEEP_SWITCH,
            PROP_LDR_AUTO_SWITCH,
            PROP_SEAT_SWITCH,
            PROP_UPPER_LED,
            PROP_BOOT_LED,
            PROP_SWITCH_GEAR_ON_REBOOT,
            PROP_ECO,
            PROP_PRV_CONTACT,
        } == {
            "brightnessDecimal",
            "hasTrip",
            "adjustTrip",
            "deleteTrip",
            "meshNodeCount",
            "lightRhythmState",
            "beepSwitch",
            "ldrAutoSwitch",
            "seatSwitch",
            "upperLed",
            "boot_led",
            "switchGearOnReboot",
            "eco",
            "prvContact",
        }

        # Missing APK models: T25N / T26N (oy0 light devices, NOT switch panels) and T2S5 (light)
        for model in ("T25N", "t25n", "T26N", "t26n", "T2S5", "t2s5"):
            phy = IOT_NAME_TO_PHYSICAL_MODEL[model]
            assert phy == "light"
            assert resolve_device_category(physical_model=phy) == DeviceCategory.LIGHT

    def test_apk_api_constants_and_user_agent(self) -> None:
        """Verify synced OkHttp user-agent and APK endpoint constants."""
        from custom_components.lipro.const.api import (
            FLYME_OAUTH_AUTHORIZE_URL,
            PATH_GET_CLOUD_CONFIG,
            PATH_GET_PHYSICAL_MODELS,
            PATH_LOGIN_FLYME_CODE,
            PATH_QUERY_GROUP_LIGHT_RHYTHM,
            PATH_QUERY_RC_LIST,
            PATH_QUERY_TIMER_CONTROL,
            PATH_QUERY_USER_COMMON,
            PATH_UPDATE_PANEL,
            PATH_UPDATE_RC,
            USER_AGENT,
        )

        assert USER_AGENT == "okhttp/5.3.2"
        assert PATH_LOGIN_FLYME_CODE == "/v1/user/token/get.do"
        assert "open-api.flyme.cn/oauth/authorize" in FLYME_OAUTH_AUTHORIZE_URL
        assert PATH_GET_PHYSICAL_MODELS == "/v1/iot/physical/model/list.do"
        assert PATH_GET_CLOUD_CONFIG == "/v1/cloud/config/get.do"
        assert (
            PATH_QUERY_TIMER_CONTROL
            == "/app/oauth/api/v1/user/query/device/query-timer-control.do"
        )
        assert (
            PATH_QUERY_GROUP_LIGHT_RHYTHM
            == "/app/oauth/api/v2/user/query/device/group/light-rhythm.do"
        )
        assert PATH_QUERY_USER_COMMON == "/app/oauth/api/v2/user/query/user/common.do"
        assert PATH_QUERY_RC_LIST == "/app/oauth/api/v1/user/query/devices/rc-list.do"
        assert PATH_UPDATE_RC == "/app/oauth/api/v1/user/remote/control/update.do"
        assert PATH_UPDATE_PANEL == "/app/oauth/api/v1/user/panel/update.do"

    def test_floor_lamp_and_presence_property_constants(self) -> None:
        """Verify dual-channel floor lamp, presence, and indicator constants from APK."""
        from custom_components.lipro.const.properties import (
            PROP_AUTO_LED,
            PROP_AUTO_LED_MODE,
            PROP_BODY_REACTIVE_DISTANCE,
            PROP_BODY_REACTIVE_LED,
            PROP_DOWN_BRI,
            PROP_DOWN_ON,
            PROP_DOWN_TEMP,
            PROP_LED_MODE,
            PROP_NO_BODY_TIME,
            PROP_SCREEN_CLOSE,
            PROP_SW_LED,
            PROP_TIMER_SCREEN_OFF,
            PROP_UP_BRI,
            PROP_UP_ON,
            PROP_UP_TEMP,
        )

        assert {
            PROP_UP_ON,
            PROP_DOWN_ON,
            PROP_UP_BRI,
            PROP_DOWN_BRI,
            PROP_UP_TEMP,
            PROP_DOWN_TEMP,
            PROP_LED_MODE,
            PROP_BODY_REACTIVE_LED,
            PROP_BODY_REACTIVE_DISTANCE,
            PROP_NO_BODY_TIME,
            PROP_AUTO_LED,
            PROP_AUTO_LED_MODE,
            PROP_SW_LED,
            PROP_SCREEN_CLOSE,
            PROP_TIMER_SCREEN_OFF,
        } == {
            "up_on",
            "down_on",
            "up_bri",
            "down_bri",
            "up_temp",
            "down_temp",
            "led_mode",
            "body_reactive_led",
            "body_reactive_distance",
            "no_body_time",
            "auto_led",
            "auto_led_mode",
            "sw_led",
            "screen_close",
            "timer_screen_off",
        }

    def test_round10_apk_command_and_api_constants(self) -> None:
        from custom_components.lipro.const.api import (
            PATH_GET_ACCOUNT_INFO,
            PATH_GET_ROOMS,
            PATH_QUERY_DEVICE_OTA_TIME,
            PATH_QUERY_GROUP_MERGE_INFO,
            PATH_QUERY_OTA_PROGRESS,
            PATH_QUERY_PRODUCT_FAQ,
        )
        from custom_components.lipro.const.properties import (
            CMD_ECO_DELETE,
            CMD_LIGHT_RHYTHM_CHANGE,
            CMD_PANEL_TOGGLE,
            CMD_PENETRATE_MESH,
            MESH_GROUP_ID_PREFIX,
            PROP_ECO_DEL,
            REMOTE_CONTROLLER_WIRE_DEVICE_TYPE,
        )

        assert CMD_PENETRATE_MESH == "PENETRATE_MESH"
        assert CMD_PANEL_TOGGLE == "PANEL_TOGGLE"
        assert CMD_LIGHT_RHYTHM_CHANGE == "LIGHT_RHYTHM_CHANGE"
        assert CMD_ECO_DELETE == "ECO_DELETE"
        assert MESH_GROUP_ID_PREFIX == "mesh_group_"
        assert REMOTE_CONTROLLER_WIRE_DEVICE_TYPE == "ff000040"
        assert PROP_ECO_DEL == "ecoDel"

        assert PATH_QUERY_OTA_PROGRESS == (
            "/app/oauth/api/v1/user/query/device/ota-progress.do"
        )
        assert PATH_QUERY_DEVICE_OTA_TIME == (
            "/app/oauth/api/v1/user/query/query-device-ota-time.do"
        )
        assert PATH_GET_ROOMS == "/v1/user/room/list.do"
        assert PATH_GET_ACCOUNT_INFO == "/v1/user/token/get-account-info.do"
        assert PATH_QUERY_GROUP_MERGE_INFO == "/v1/user/group/merge/info.do"
        assert PATH_QUERY_PRODUCT_FAQ == "/v1/iot/product/faq/list.do"
