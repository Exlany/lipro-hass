"""Command builder for constructing command payloads and traces."""

from __future__ import annotations

from time import monotonic
from typing import TYPE_CHECKING, Final

from ....command.result_policy import should_skip_immediate_post_refresh
from ...types import CommandTrace

if TYPE_CHECKING:
    from ....device import LiproDevice

_SLIDER_LIKE_PROPERTIES: Final[frozenset[str]] = frozenset(
    {
        "brightness",
        "temperature",
        "colorTemperature",
        "fanGear",
        "position",
        "hotTemp",
    }
)


class CommandBuilder:
    """Build command traces and prepare command metadata."""

    def __init__(self, *, debug_mode: bool = False) -> None:
        """Initialize command builder.

        Args:
            debug_mode: Whether to enable detailed trace recording
        """
        self._debug_mode = debug_mode

    def build_trace(
        self,
        *,
        device: LiproDevice,
        command: str,
        properties: list[dict[str, str]] | None,
    ) -> CommandTrace:
        """Build initial command trace with device and timing metadata.

        Args:
            device: Target device
            command: Command name
            properties: Optional command properties

        Returns:
            Trace dictionary with initial metadata
        """
        return {
            "device_serial": device.serial,
            "device_name": device.name,
            "device_type": device.device_type,
            "is_group": device.is_group,
            "command": command,
            "properties": properties,
            "start_time": monotonic(),
            "success": False,
        }

    def should_skip_immediate_refresh(
        self,
        *,
        command: str,
        properties: list[dict[str, str]] | None,
    ) -> bool:
        """Determine if immediate post-command refresh should be skipped.

        Slider-like properties (brightness, temperature, fan gear, position)
        generate rapid updates. Skip immediate refresh to reduce API load.

        Args:
            command: Command name
            properties: Command properties

        Returns:
            True if immediate refresh should be skipped
        """
        return should_skip_immediate_post_refresh(
            command=command,
            properties=properties,
            slider_like_properties=_SLIDER_LIKE_PROPERTIES,
        )


__all__ = ["CommandBuilder"]
