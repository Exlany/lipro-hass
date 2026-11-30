"""Device catalog projection for first-time setup."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..const.api import DEVICE_LIST_PAGE_SIZE, MAX_DEVICE_LIST_PAGES
from ..core.api import LiproApiError
from ..core.device import LiproDevice

if TYPE_CHECKING:
    from ..core.protocol import LiproProtocolFacade


@dataclass(frozen=True, slots=True)
class DeviceSelection:
    """Hold the validated entry and its device choices until confirmation."""

    title: str
    entry_data: dict[str, object]
    devices: dict[str, str]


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
        for row in page.get("devices", []):
            device = LiproDevice.from_api_data(dict(row))
            if not device.serial or device.capabilities.is_gateway:
                continue
            label = " / ".join(
                part
                for part in (row.get("homeName"), device.room_name, device.name)
                if isinstance(part, str) and part.strip()
            )
            choices[device.serial] = f"{label} ({device.serial})"
        if not page.get("has_more", False):
            return choices
    raise LiproApiError("Device catalog exceeded its pagination limit")
