"""Device catalog projection for first-time setup."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const.api import DEVICE_LIST_PAGE_SIZE, MAX_DEVICE_LIST_PAGES
from ..core.api import LiproApiError
from ..core.device import LiproDevice

if TYPE_CHECKING:
    from ..core.auth import AuthBootstrapSeed
    from ..core.protocol import LiproProtocolFacade


@dataclass(slots=True)
class DeviceImport:
    """Hold the validated setup data until the user chooses how to import."""

    entry_data: dict[str, object]
    auth_seed: AuthBootstrapSeed
    devices: dict[str, str] | None = None


async def async_load_device_choices(
    protocol: LiproProtocolFacade,
) -> dict[str, str]:
    """List importable devices by canonical serial."""
    choices: dict[str, str] = {}
    for page_number in range(MAX_DEVICE_LIST_PAGES):
        page = await protocol.get_devices(
            offset=page_number * DEVICE_LIST_PAGE_SIZE,
            limit=DEVICE_LIST_PAGE_SIZE,
        )
        for row in page["devices"]:
            device = LiproDevice.from_api_data(dict(row))
            if device.capabilities.is_gateway:
                continue
            label = " / ".join(
                part
                for part in (row.get("homeName"), device.room_name, device.name)
                if isinstance(part, str) and part.strip()
            )
            choices[device.serial] = f"{label} ({device.serial})"
        if not page["has_more"]:
            return choices
    raise LiproApiError("Device catalog exceeded its pagination limit")
