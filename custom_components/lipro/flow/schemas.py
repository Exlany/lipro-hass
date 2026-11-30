"""Schemas for the Lipro config flow."""

from __future__ import annotations

import probatio as vol

from homeassistant.const import CONF_DEVICES, CONF_PASSWORD
from homeassistant.helpers import selector

from ..const.config import (
    CONF_PHONE,
    CONF_REMEMBER_PASSWORD_HASH,
    DEFAULT_REMEMBER_PASSWORD_HASH,
)


def text_selector(*, multiple: bool = False) -> selector.TextSelector:
    """Create a plain text selector."""
    return selector.TextSelector(
        selector.TextSelectorConfig(
            type=selector.TextSelectorType.TEXT, multiple=multiple
        )
    )


def password_selector() -> selector.TextSelector:
    """Create a password selector."""
    return selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    )


STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PHONE): text_selector(),
        vol.Required(CONF_PASSWORD): password_selector(),
        vol.Optional(
            CONF_REMEMBER_PASSWORD_HASH,
            default=DEFAULT_REMEMBER_PASSWORD_HASH,
        ): bool,
    },
)
STEP_REAUTH_DATA_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): password_selector()})


def build_device_selection_schema(devices: dict[str, str]) -> vol.Schema:
    """Build a multi-select for the devices returned by Lipro."""
    return vol.Schema(
        {
            vol.Required(CONF_DEVICES, default=list): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value=serial, label=label)
                        for serial, label in devices.items()
                    ],
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
        }
    )


def build_reconfigure_data_schema(
    default_phone: str,
    *,
    default_remember_password_hash: bool,
) -> vol.Schema:
    """Build schema for the reconfigure step."""
    return vol.Schema(
        {
            vol.Required(CONF_PHONE, default=default_phone): text_selector(),
            vol.Required(CONF_PASSWORD): password_selector(),
            vol.Optional(
                CONF_REMEMBER_PASSWORD_HASH,
                default=default_remember_password_hash,
            ): bool,
        },
    )
