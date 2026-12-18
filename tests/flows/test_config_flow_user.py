"""Tests for Lipro config flow.

These tests require pytest-homeassistant-custom-component to provide the 'hass' fixture.
Install with: pip install pytest-homeassistant-custom-component

Note: On Windows, this may require Microsoft C++ Build Tools.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.lipro.config_flow import LiproConfigFlow
from custom_components.lipro.const.base import DOMAIN
from custom_components.lipro.const.config import (
    CONF_COMMAND_RESULT_VERIFY,
    CONF_DEVICE_FILTER_DID_MODE,
    CONF_DEVICE_FILTER_SERIALS,
    CONF_PASSWORD_HASH,
    CONF_PHONE,
    CONF_PHONE_ID,
    CONF_REMEMBER_PASSWORD_HASH,
)
from custom_components.lipro.core.api import (
    LiproApiError,
    LiproAuthError,
    LiproConnectionError,
)
from custom_components.lipro.core.auth import AuthSessionSnapshot, LiproAuthManager
from custom_components.lipro.core.coordinator.runtime.device_runtime import (
    DeviceRuntime,
)
from custom_components.lipro.core.device.identity_index import DeviceIdentityIndex
from custom_components.lipro.flow.login import ConfigEntryLoginProjection
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import AbortFlow, FlowResultType, InvalidData
from tests.flows.support import _get_schema_field

_LOGIN_INPUT = {CONF_PHONE: "13800000000", CONF_PASSWORD: "testpassword"}
_MANUAL_IMPORT = {"next_step_id": "select_devices"}
_ONE_DEVICE_PAGE = {
    "devices": [{"serial": "03ab000000000001", "deviceName": "Test light", "type": 1}],
    "has_more": False,
}


async def test_form_user_can_import_all_without_loading_device_choices(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """Create and refresh an unfiltered entry using the original setup path."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )

    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "import_mode"
    assert result["menu_options"] == ["import_all", "select_devices"]
    assert not hass.config_entries.async_entries(DOMAIN)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "import_all"}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["user_id"] == 10001
    assert result["data"]["access_token"] == "test_access_token"
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options == {CONF_COMMAND_RESULT_VERIFY: True}
    mock_lipro_client.get_devices.assert_not_awaited()

    mock_lipro_client.get_devices.side_effect = [
        {**_ONE_DEVICE_PAGE, "has_more": True},
        LiproConnectionError("Device list request timed out"),
    ]
    runtime = DeviceRuntime(
        protocol=mock_lipro_client,
        auth_manager=LiproAuthManager(mock_lipro_client),
        device_identity_index=DeviceIdentityIndex(),
        filter_config_options=entry.options,
    )
    assert set((await runtime.refresh_devices()).devices) == {"03ab000000000001"}
    mock_lipro_client.get_devices.assert_awaited_once_with(offset=0, limit=100)


async def test_form_user(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client,
) -> None:
    """Select a subset across cloud pages before importing any devices."""
    first_page = {
        "devices": [
            {"serial": "1", "deviceId": 2, "deviceName": "Desk light", "type": 1},
            {
                "serial": "03ab000000000002",
                "deviceId": 1,
                "deviceName": "Ceiling light",
                "roomName": "Living room",
                "type": 1,
            },
            {
                "serial": "03ab000000000004",
                "deviceName": "Gateway",
                "type": 11,
            },
        ],
        "has_more": True,
    }
    second_page = {
        "devices": [
            {
                "serial": "03ab000000000003",
                "deviceName": "Ceiling light",
                "roomName": "Bedroom",
                "type": 1,
                "online": False,
            },
        ],
        "has_more": False,
    }
    mock_lipro_client.get_devices.side_effect = [first_page, second_page]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**_LOGIN_INPUT, CONF_REMEMBER_PASSWORD_HASH: True},
    )
    assert result["type"] is FlowResultType.MENU
    mock_lipro_client.get_devices.assert_not_awaited()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "select_devices"
    assert not hass.config_entries.async_entries(DOMAIN)
    schema = result["data_schema"]
    assert schema is not None
    selector = _get_schema_field(schema, "devices")
    assert selector.config["options"] == [
        {"value": "1", "label": "Desk light (1)"},
        {
            "value": "03ab000000000002",
            "label": "Living room / Ceiling light (03ab000000000002)",
        },
        {
            "value": "03ab000000000003",
            "label": "Bedroom / Ceiling light (03ab000000000003)",
        },
    ]

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"devices": ["1", "03ab000000000003"]},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Lipro (138****0000)"
    assert result["data"][CONF_PHONE] == "13800000000"
    # Password is stored as hash, not plain text
    assert result["data"][CONF_REMEMBER_PASSWORD_HASH] is True
    assert CONF_PASSWORD_HASH in result["data"]
    assert result["data"]["access_token"] == "test_access_token"
    assert result["data"]["refresh_token"] == "test_refresh_token"
    assert result["data"]["user_id"] == 10001
    assert CONF_PHONE_ID in result["data"]
    created_entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert created_entry.options[CONF_COMMAND_RESULT_VERIFY] is True
    assert created_entry.options[CONF_DEVICE_FILTER_DID_MODE] == "include"
    assert len(mock_setup_entry.mock_calls) == 1
    mock_lipro_client.login.assert_awaited_once()
    assert mock_lipro_client.login.await_args.kwargs["password_is_hashed"] is True

    mock_lipro_client.get_devices.side_effect = [first_page, second_page]
    runtime = DeviceRuntime(
        protocol=mock_lipro_client,
        auth_manager=LiproAuthManager(mock_lipro_client),
        device_identity_index=DeviceIdentityIndex(),
        filter_config_options=created_entry.options,
    )
    assert set((await runtime.refresh_devices()).devices) == {
        "1",
        "03ab000000000003",
    }


async def test_form_user_without_remember_password_does_not_store_hash(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """Remember-password toggle should control whether password hash is persisted."""
    mock_lipro_client.get_devices.return_value = _ONE_DEVICE_PAGE
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**_LOGIN_INPUT, CONF_REMEMBER_PASSWORD_HASH: False},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"devices": ["03ab000000000001"]}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_REMEMBER_PASSWORD_HASH] is False
    assert CONF_PASSWORD_HASH not in result["data"]


async def test_form_user_requires_at_least_one_device(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """Keep the selection open when no device is selected."""
    mock_lipro_client.get_devices.return_value = _ONE_DEVICE_PAGE
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    assert result["step_id"] == "select_devices"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"devices": []}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"devices": "no_device_selected"}
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {"devices": ["unknown-device"]}
        )
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_form_user_aborts_when_catalog_has_no_devices(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """Manual import reports an empty catalog."""
    mock_lipro_client.get_devices.return_value = {"devices": [], "has_more": False}
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices"
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_form_user_can_retry_after_device_discovery_failure(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """A failed catalog request can be retried without creating an entry."""
    mock_lipro_client.get_devices.side_effect = [
        LiproConnectionError("catalog request failed"),
        _ONE_DEVICE_PAGE,
    ]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "device_discovery_failed"}
    assert not hass.config_entries.async_entries(DOMAIN)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    assert result["step_id"] == "select_devices"


async def test_form_user_accepts_large_catalog_selection(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
) -> None:
    """Store all selected serials without splitting or truncating the list."""
    serials = [f"03ab{i:012x}" for i in range(200)] + ["serial, with delimiter"]
    devices = [{"serial": serial, "type": 1} for serial in serials]
    mock_lipro_client.get_devices.side_effect = [
        {"devices": devices[:100], "has_more": True},
        {"devices": devices[100:200], "has_more": True},
        {"devices": devices[200:], "has_more": False},
    ]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    assert result["step_id"] == "select_devices"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"devices": serials}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options[CONF_DEVICE_FILTER_SERIALS] == serials


@pytest.mark.parametrize("refreshed_user_id", [0, 10002])
async def test_form_user_keeps_account_when_catalog_refreshes_tokens(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client: MagicMock,
    refreshed_user_id: int,
) -> None:
    """Keep the authenticated account and save the tokens rotated during discovery."""
    mock_lipro_client.refresh_access_token.return_value = {
        "access_token": "rotated_access",
        "refresh_token": "rotated_refresh",
        "user_id": refreshed_user_id,
        "biz_id": None,
    }

    async def list_devices_after_401(**kwargs: int) -> dict[str, object]:
        await mock_lipro_client.set_token_refresh_callback.call_args.args[0]()
        return _ONE_DEVICE_PAGE

    mock_lipro_client.get_devices.side_effect = list_devices_after_401
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _LOGIN_INPUT
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _MANUAL_IMPORT
    )
    if refreshed_user_id:
        assert result["step_id"] == "user"
        assert result["errors"] == {"base": "invalid_response"}
        assert not hass.config_entries.async_entries(DOMAIN)
        return

    assert result["step_id"] == "select_devices"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"devices": ["03ab000000000001"]}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["user_id"] == 10001
    assert result["data"]["biz_id"] == "test_biz_id"
    assert result["data"]["access_token"] == "rotated_access"
    assert result["data"]["refresh_token"] == "rotated_refresh"


async def test_form_invalid_auth(
    hass: HomeAssistant,
    mock_lipro_client_auth_error,
) -> None:
    """Test form shows error on invalid auth."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PHONE: "13800000000",
            CONF_PASSWORD: "wrongpassword",
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_form_user_reuses_phone_id_across_retries(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """User flow should reuse phone_id when the user retries credentials."""
    from custom_components.lipro.core.api import LiproAuthError

    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(
            side_effect=[
                LiproAuthError("Invalid credentials"),
                {
                    "access_token": "test_access_token",
                    "refresh_token": "test_refresh_token",
                    "user_id": 10001,
                    "biz_id": "test_biz_id",
                },
            ]
        )
        mock_client.get_devices.return_value = _ONE_DEVICE_PAGE

        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_USER},
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "wrongpassword",
            },
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], _MANUAL_IMPORT
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"devices": ["03ab000000000001"]}
        )
        await hass.async_block_till_done()

        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert len({call.args[0] for call in mock_client_class.call_args_list}) == 1


async def test_form_invalid_phone_sets_field_error(hass: HomeAssistant) -> None:
    """Invalid phone format should highlight the phone field."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PHONE: "not-a-phone",
            CONF_PASSWORD: "testpassword",
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_PHONE: "invalid_phone"}


async def test_form_invalid_password_sets_field_error(hass: HomeAssistant) -> None:
    """Invalid password format should highlight the password field."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PHONE: "13800000000",
            CONF_PASSWORD: "",
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_PASSWORD: "invalid_password"}


async def test_form_user_recovers_after_invalid_auth(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
) -> None:
    """Test user flow can recover and finish after an auth error."""
    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(
            side_effect=[
                LiproAuthError("Invalid credentials"),
                {
                    "access_token": "test_access_token",
                    "refresh_token": "test_refresh_token",
                    "user_id": 10001,
                    "biz_id": "test_biz_id",
                },
            ]
        )
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "wrongpassword",
            },
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "correctpassword",
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "import_all"}
        )
        await hass.async_block_till_done()

        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "Lipro (138****0000)"
        assert result["data"]["access_token"] == "test_access_token"
        assert mock_client.login.await_count == 2
        mock_client.get_devices.assert_not_awaited()


async def test_form_cannot_connect(
    hass: HomeAssistant,
    mock_lipro_client_connection_error,
) -> None:
    """Test form shows error on connection failure."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PHONE: "13800000000",
            CONF_PASSWORD: "testpassword",
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_form_malformed_login_response(
    hass: HomeAssistant,
) -> None:
    """Test form maps malformed login responses to invalid_response."""
    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(side_effect=ValueError("bad payload"))

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_response"}


def test_config_entry_login_projection_rejects_missing_required_fields() -> None:
    """Projection should reject malformed auth-session snapshots."""
    with pytest.raises(ValueError, match="missing access_token"):
        ConfigEntryLoginProjection.from_auth_session(
            AuthSessionSnapshot(
                access_token=None,
                refresh_token="refresh",
                user_id=10001,
                expires_at=123.0,
                phone_id="phone-id",
                biz_id="biz-id",
            )
        )


async def test_form_invalid_auth_session_projection_maps_to_invalid_response(
    hass: HomeAssistant,
) -> None:
    """Malformed auth-session projections should fail closed as invalid_response."""
    with patch.object(
        LiproConfigFlow,
        "_async_do_login",
        AsyncMock(
            return_value=AuthSessionSnapshot(
                access_token=None,
                refresh_token="refresh",
                user_id=10001,
                expires_at=123.0,
                phone_id="phone-id",
                biz_id="biz-id",
            )
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_response"}


async def test_form_unexpected_error_maps_to_unexpected_error(
    hass: HomeAssistant,
) -> None:
    """Test truly unexpected exceptions map to unexpected_error."""
    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(side_effect=RuntimeError("boom"))

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "unexpected_error"}


async def test_form_lipro_api_error_maps_to_api_error(
    hass: HomeAssistant,
) -> None:
    """Test form maps non-auth/non-connection LiproApiError to api_error."""
    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(side_effect=LiproApiError("API failure"))

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "api_error"}


async def test_form_abortflow_propagates(
    hass: HomeAssistant,
) -> None:
    """Test AbortFlow from login is propagated as flow abort."""
    with patch(
        "custom_components.lipro.config_flow.LiproProtocolFacade",
        autospec=True,
    ) as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.login = AsyncMock(side_effect=AbortFlow("test_abort"))

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PHONE: "13800000000",
                CONF_PASSWORD: "testpassword",
            },
        )

        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "test_abort"


async def test_async_try_login_propagates_cancelled_error(
    hass: HomeAssistant,
) -> None:
    """CancelledError from login should always propagate."""
    flow = LiproConfigFlow()
    flow.hass = hass

    with (
        patch.object(
            flow,
            "_async_do_login",
            AsyncMock(side_effect=asyncio.CancelledError()),
        ),
        pytest.raises(asyncio.CancelledError),
    ):
        await flow._async_try_login(
            "13800000000",
            "hashed-password",
            "phone-id",
            {},
            "login",
        )


async def test_async_do_login_uses_shared_headless_boot_contract(
    hass: HomeAssistant,
) -> None:
    """Config flow login should inward to the shared headless boot seam."""
    flow = LiproConfigFlow()
    flow.hass = hass
    auth_session = AuthSessionSnapshot(
        access_token="access",
        refresh_token="refresh",
        user_id=10001,
        expires_at=123.0,
        phone_id="phone-id",
        biz_id="biz-id",
    )
    boot_context = MagicMock(name="boot_context")
    boot_context.async_login_with_password_hash = AsyncMock(return_value=auth_session)

    with (
        patch(
            "custom_components.lipro.config_flow.async_get_clientsession",
            return_value=MagicMock(name="session"),
        ) as mock_get_session,
        patch(
            "custom_components.lipro.config_flow.build_headless_boot_context",
            return_value=boot_context,
        ) as mock_build,
    ):
        result = await flow._async_do_login(
            "13800000000",
            "hashed-password",
            "phone-id",
        )

    assert result == auth_session
    mock_get_session.assert_called_once_with(hass)
    mock_build.assert_called_once()
    seed, session = mock_build.call_args.args
    assert seed.phone == "13800000000"
    assert seed.phone_id == "phone-id"
    assert seed.password_hash == "hashed-password"
    assert session is mock_get_session.return_value
    boot_context.async_login_with_password_hash.assert_awaited_once_with()


async def test_form_already_configured(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_lipro_client,
) -> None:
    """Test form aborts when account already configured."""
    # Create an existing entry using MockConfigEntry
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Lipro (138****0000)",
        data={
            CONF_PHONE: "13800000000",
            CONF_PASSWORD_HASH: "e10adc3949ba59abbe56e057f20f883e",
            CONF_PHONE_ID: "550e8400-e29b-41d4-a716-446655440000",
            "access_token": "old_token",
            "refresh_token": "old_refresh",
            "user_id": 10001,
        },
        unique_id="lipro_10001",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PHONE: "13800000000",
            CONF_PASSWORD: "testpassword",
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_import_steps_require_prepared_state() -> None:
    """Import steps reject invocation before login prepares device import state."""
    flow = LiproConfigFlow()

    with pytest.raises(RuntimeError, match="Device import state was not prepared"):
        await flow.async_step_import_all()

    with pytest.raises(RuntimeError, match="Device import state was not prepared"):
        await flow.async_step_select_devices()
