"""Config flow for Lipro integration."""

from __future__ import annotations

from dataclasses import replace
import logging
from typing import cast
import uuid

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_DEVICES
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const.base import DOMAIN
from .const.config import (
    CONF_COMMAND_RESULT_VERIFY,
    CONF_DEVICE_FILTER_DID_MODE,
    CONF_DEVICE_FILTER_SERIALS,
    CONF_PHONE,
    DEFAULT_COMMAND_RESULT_VERIFY,
    DEVICE_FILTER_MODE_INCLUDE,
)
from .core import LiproApiError, LiproAuthManager, LiproProtocolFacade
from .core.auth import AuthBootstrapSeed, AuthSessionSnapshot
from .core.utils.log_safety import safe_error_placeholder
from .flow.credentials import mask_phone_for_title as _mask_phone_for_title
from .flow.device_selection import DeviceImport, async_load_device_choices
from .flow.login import (
    ConfigEntryLoginProjection,
    async_do_hashed_login as _async_do_hashed_login,
    async_try_hashed_login as _async_try_hashed_login,
)
from .flow.options_flow import LiproOptionsFlow
from .flow.schemas import (
    STEP_REAUTH_DATA_SCHEMA,
    STEP_USER_DATA_SCHEMA,
    build_device_selection_schema,
    build_reconfigure_data_schema as _build_reconfigure_data_schema,
)
from .flow.step_handlers import (
    async_handle_reauth_confirm_step as _async_handle_reauth_confirm_step,
    async_handle_reconfigure_step as _async_handle_reconfigure_step,
    async_handle_user_step as _async_handle_user_step,
)
from .flow.submission import (
    UserFlowSubmission,
    build_reauth_description_placeholders as _build_reauth_description_placeholders,
    resolve_entry_remember_password_hash as _resolve_entry_remember_password_hash,
)
from .headless.boot import (
    build_headless_boot_context,
    build_password_boot_seed as _build_password_boot_seed,
)

_LOGGER = logging.getLogger(__name__)


class LiproConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Lipro."""

    VERSION = 1
    MINOR_VERSION = 1

    _user_flow_phone_id: str | None = None
    _device_import: DeviceImport | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LiproOptionsFlow:
        """Get the options flow for this handler."""
        return LiproOptionsFlow()

    def _ensure_user_flow_phone_id(self) -> str:
        """Return the sticky phone_id reused across user-step retries."""
        if not self._user_flow_phone_id:
            self._user_flow_phone_id = str(uuid.uuid4())
        return self._user_flow_phone_id

    @staticmethod
    def _entry_data_from_auth_session(
        auth_session: AuthSessionSnapshot,
        *,
        phone: str,
        password_hash: str,
        phone_id: str,
        remember_password_hash: bool,
    ) -> tuple[ConfigEntryLoginProjection, dict[str, object]]:
        """Project one auth session to config-entry data."""
        entry_login = ConfigEntryLoginProjection.from_auth_session(auth_session)
        return (
            entry_login,
            entry_login.to_entry_data(
                phone,
                password_hash,
                phone_id,
                remember_password_hash=remember_password_hash,
            ),
        )

    @staticmethod
    def _set_invalid_auth_session_error(
        errors: dict[str, str],
        *,
        context_name: str,
        err: ValueError,
    ) -> None:
        """Map malformed auth/session projections back to one flow error."""
        _LOGGER.error(
            "Malformed auth session during %s (%s)",
            context_name,
            safe_error_placeholder(err),
            exc_info=_LOGGER.isEnabledFor(logging.DEBUG),
        )
        errors["base"] = "invalid_response"

    def _show_user_form(self, errors: dict[str, str]) -> ConfigFlowResult:
        """Show the initial user form."""
        self._device_import = None
        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            last_step=False,
        )

    async def _async_prepare_device_import(
        self,
        submission: UserFlowSubmission,
        *,
        phone_id: str,
        auth_session: AuthSessionSnapshot,
    ) -> ConfigFlowResult:
        """Validate the account and offer a choice of import modes."""
        entry_login, entry_data = self._entry_data_from_auth_session(
            auth_session,
            phone=submission.phone,
            password_hash=submission.password_hash,
            phone_id=phone_id,
            remember_password_hash=submission.remember_password_hash,
        )
        await self.async_set_unique_id(f"lipro_{entry_login.user_id}")
        self._abort_if_unique_id_configured()
        self._device_import = DeviceImport(
            entry_data=entry_data,
            auth_seed=AuthBootstrapSeed(
                phone=submission.phone,
                phone_id=phone_id,
                access_token=entry_login.access_token,
                refresh_token=entry_login.refresh_token,
                user_id=entry_login.user_id,
                expires_at=auth_session.expires_at,
                biz_id=entry_login.biz_id,
            ),
        )
        return await self.async_step_import_mode()

    async def async_step_import_mode(
        self, user_input: dict[str, object] | None = None
    ) -> ConfigFlowResult:
        """Offer all-device import or manual selection."""
        return self.async_show_menu(
            step_id="import_mode",
            menu_options=["import_all", "select_devices"],
        )

    def _create_user_entry(
        self, pending_import: DeviceImport, serials: list[str] | None = None
    ) -> ConfigFlowResult:
        """Create the entry with a device filter only for a manual selection."""
        self._abort_if_unique_id_configured()
        options: dict[str, object] = {
            CONF_COMMAND_RESULT_VERIFY: DEFAULT_COMMAND_RESULT_VERIFY
        }
        if serials is not None:
            options[CONF_DEVICE_FILTER_DID_MODE] = DEVICE_FILTER_MODE_INCLUDE
            options[CONF_DEVICE_FILTER_SERIALS] = list(dict.fromkeys(serials))
        return self.async_create_entry(
            title=f"Lipro ({_mask_phone_for_title(pending_import.auth_seed.phone)})",
            data=pending_import.entry_data,
            options=options,
        )

    async def async_step_import_all(
        self, user_input: dict[str, object] | None = None
    ) -> ConfigFlowResult:
        """Create an unfiltered entry using the normal runtime setup."""
        if self._device_import is None:
            raise RuntimeError("Device import state was not prepared")
        return self._create_user_entry(self._device_import)

    async def _async_prepare_device_selection(
        self, pending_import: DeviceImport
    ) -> ConfigFlowResult:
        """Load the catalog when the user chooses manual selection."""
        auth_seed = pending_import.auth_seed
        try:
            boot_context = build_headless_boot_context(
                auth_seed,
                async_get_clientsession(self.hass),
                protocol_factory=LiproProtocolFacade,
                auth_manager_factory=LiproAuthManager,
            )
            devices = await async_load_device_choices(boot_context.protocol)
            if not devices:
                return self.async_abort(reason="no_devices")

            refreshed_session = boot_context.auth_session_snapshot()
            if refreshed_session.user_id not in (None, 0, auth_seed.user_id):
                msg = "Device discovery changed the authenticated user"
                raise ValueError(msg)
            entry_login = ConfigEntryLoginProjection.from_auth_session(
                replace(
                    refreshed_session,
                    user_id=auth_seed.user_id,
                    biz_id=refreshed_session.biz_id or auth_seed.biz_id,
                )
            )
        except LiproApiError as err:
            _LOGGER.warning("Device discovery failed (%s)", safe_error_placeholder(err))
            return self._show_user_form({"base": "device_discovery_failed"})
        except ValueError as err:
            errors: dict[str, str] = {}
            self._set_invalid_auth_session_error(
                errors, context_name="device discovery", err=err
            )
            return self._show_user_form(errors)

        pending_import.entry_data.update(entry_login.to_session_data())
        pending_import.devices = devices
        return await self.async_step_select_devices()

    async def async_step_select_devices(
        self, user_input: dict[str, object] | None = None
    ) -> ConfigFlowResult:
        """Create the entry once the user chooses which devices to import."""
        pending_import = self._device_import
        if pending_import is None:
            raise RuntimeError("Device import state was not prepared")
        if pending_import.devices is None:
            return await self._async_prepare_device_selection(pending_import)

        errors: dict[str, str] = {}
        if user_input is not None:
            serials = cast("list[str]", user_input[CONF_DEVICES])
            if serials:
                return self._create_user_entry(pending_import, serials)
            errors[CONF_DEVICES] = "no_device_selected"

        return self.async_show_form(
            step_id="select_devices",
            data_schema=build_device_selection_schema(pending_import.devices),
            errors=errors,
            last_step=True,
        )

    def _show_reauth_form(
        self,
        reauth_entry: ConfigEntry,
        errors: dict[str, str],
    ) -> ConfigFlowResult:
        """Show the reauth confirmation form."""
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_DATA_SCHEMA,
            errors=errors,
            description_placeholders=_build_reauth_description_placeholders(
                reauth_entry
            ),
        )

    def _show_reconfigure_form(
        self,
        reconfigure_entry: ConfigEntry,
        errors: dict[str, str],
    ) -> ConfigFlowResult:
        """Show the reconfigure form."""
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_reconfigure_data_schema(
                reconfigure_entry.data.get(CONF_PHONE, ""),
                default_remember_password_hash=_resolve_entry_remember_password_hash(
                    reconfigure_entry.data
                ),
            ),
            errors=errors,
        )

    async def _async_do_login(
        self,
        phone: str,
        password_hash: str,
        phone_id: str,
    ) -> AuthSessionSnapshot:
        """Perform login and return the formal auth/session snapshot."""
        return await _async_do_hashed_login(
            hass=self.hass,
            phone=phone,
            password_hash=password_hash,
            phone_id=phone_id,
            get_client_session=async_get_clientsession,
            build_boot_context=build_headless_boot_context,
            build_password_boot_seed=_build_password_boot_seed,
            protocol_factory=LiproProtocolFacade,
            auth_manager_factory=LiproAuthManager,
        )

    async def _async_try_login(
        self,
        phone: str,
        password_hash: str,
        phone_id: str,
        errors: dict[str, str],
        context_name: str,
    ) -> AuthSessionSnapshot | None:
        """Attempt login and populate errors dict on failure."""
        return await _async_try_hashed_login(
            phone=phone,
            password_hash=password_hash,
            phone_id=phone_id,
            errors=errors,
            context_name=context_name,
            do_login=self._async_do_login,
            logger=_LOGGER,
        )

    async def async_step_user(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        return await _async_handle_user_step(self, user_input, logger=_LOGGER)

    async def async_step_reauth(
        self, entry_data: dict[str, object]
    ) -> ConfigFlowResult:
        """Handle reauthorization."""
        del entry_data
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Handle reauthorization confirmation."""
        return await _async_handle_reauth_confirm_step(
            self,
            user_input,
            logger=_LOGGER,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, object] | None = None,
    ) -> ConfigFlowResult:
        """Handle reconfiguration."""
        return await _async_handle_reconfigure_step(
            self,
            user_input,
            logger=_LOGGER,
        )
