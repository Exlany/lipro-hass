"""Host-neutral device category enumeration for Lipro integration."""

from __future__ import annotations

from enum import Enum, auto
from functools import cache

__all__ = [
    "DeviceCategory",
    "get_device_category",
    "is_light_category",
    "is_sensor_category",
    "is_switch_category",
    "resolve_device_category",
]


class DeviceCategory(Enum):
    """Device category enumeration derived from normalized device metadata."""

    LIGHT = auto()
    FAN_LIGHT = auto()
    CURTAIN = auto()
    SWITCH = auto()
    OUTLET = auto()
    HEATER = auto()
    BODY_SENSOR = auto()
    DOOR_SENSOR = auto()
    GATEWAY = auto()
    UNKNOWN = auto()


@cache
def _get_device_category_map() -> dict[str, DeviceCategory]:
    """Build and cache the device type to category mapping."""
    from .device_types import (  # noqa: PLC0415
        DEVICE_TYPE_CEILING_LAMP,
        DEVICE_TYPE_CURTAIN,
        DEVICE_TYPE_DESK_LAMP,
        DEVICE_TYPE_FAN_LIGHT,
        DEVICE_TYPE_GATEWAY,
        DEVICE_TYPE_HEATER,
        DEVICE_TYPE_LED,
        DEVICE_TYPE_OUTLET,
        DEVICE_TYPE_PANEL,
        DEVICE_TYPE_SENSOR_D1,
        DEVICE_TYPE_SENSOR_M1,
    )

    return {
        DEVICE_TYPE_LED: DeviceCategory.LIGHT,
        DEVICE_TYPE_CEILING_LAMP: DeviceCategory.LIGHT,
        DEVICE_TYPE_DESK_LAMP: DeviceCategory.LIGHT,
        DEVICE_TYPE_FAN_LIGHT: DeviceCategory.FAN_LIGHT,
        DEVICE_TYPE_CURTAIN: DeviceCategory.CURTAIN,
        DEVICE_TYPE_PANEL: DeviceCategory.SWITCH,
        DEVICE_TYPE_OUTLET: DeviceCategory.OUTLET,
        DEVICE_TYPE_HEATER: DeviceCategory.HEATER,
        DEVICE_TYPE_SENSOR_M1: DeviceCategory.BODY_SENSOR,
        DEVICE_TYPE_SENSOR_D1: DeviceCategory.DOOR_SENSOR,
        DEVICE_TYPE_GATEWAY: DeviceCategory.GATEWAY,
    }


_PHYSICAL_MODEL_TO_CATEGORY: dict[str, DeviceCategory] = {
    "light": DeviceCategory.LIGHT,
    "fanLight": DeviceCategory.FAN_LIGHT,
    "curtain": DeviceCategory.CURTAIN,
    "doorSensor": DeviceCategory.DOOR_SENSOR,
    "bodySensor": DeviceCategory.BODY_SENSOR,
    "heater": DeviceCategory.HEATER,
    "gateway": DeviceCategory.GATEWAY,
    "switch": DeviceCategory.SWITCH,
    "outlet": DeviceCategory.OUTLET,
    "floorLight": DeviceCategory.LIGHT,
    "irRemote": DeviceCategory.GATEWAY,
}

_INT_TYPE_TO_CATEGORY: dict[int, DeviceCategory] = {
    1: DeviceCategory.LIGHT,
    2: DeviceCategory.CURTAIN,
    3: DeviceCategory.SWITCH,
    4: DeviceCategory.LIGHT,
    5: DeviceCategory.LIGHT,
    6: DeviceCategory.LIGHT,
    7: DeviceCategory.HEATER,
    8: DeviceCategory.BODY_SENSOR,
    9: DeviceCategory.FAN_LIGHT,
    10: DeviceCategory.DOOR_SENSOR,
    11: DeviceCategory.GATEWAY,
}


_PHYSICAL_MODEL_LOWER_TO_CATEGORY: dict[str, DeviceCategory] = {
    key.lower(): value for key, value in _PHYSICAL_MODEL_TO_CATEGORY.items()
}


def _lookup_physical_model(model: str) -> DeviceCategory | None:
    """Resolve a physical model string case-insensitively."""
    cleaned = model.strip()
    if not cleaned:
        return None
    return _PHYSICAL_MODEL_TO_CATEGORY.get(
        cleaned
    ) or _PHYSICAL_MODEL_LOWER_TO_CATEGORY.get(cleaned.lower())


def get_device_category(device_type_hex: str) -> DeviceCategory:
    """Return the normalized host-neutral category for one device type hex."""
    return _get_device_category_map().get(
        device_type_hex.strip().lower(), DeviceCategory.UNKNOWN
    )


def resolve_device_category(
    *,
    physical_model: str | None = None,
    iot_name: str = "",
    device_type: int | None = None,
    device_type_hex: str | None = None,
) -> DeviceCategory:
    """Resolve host-neutral category independently of wire ``deviceType`` hex.

    Precedence matches official app metadata:
    1. ``physical_model``
    2. ``iot_name`` (via ``IOT_NAME_TO_PHYSICAL_MODEL``)
    3. ``device_type`` integer fallback
    4. ``device_type_hex`` fallback
    """
    if physical_model and (category := _lookup_physical_model(physical_model)):
        return category

    if iot_name:
        from .device_types import IOT_NAME_TO_PHYSICAL_MODEL  # noqa: PLC0415

        cleaned_iot_name = iot_name.strip()
        normalized_model = IOT_NAME_TO_PHYSICAL_MODEL.get(
            cleaned_iot_name
        ) or IOT_NAME_TO_PHYSICAL_MODEL.get(cleaned_iot_name.lower())
        if normalized_model and (category := _lookup_physical_model(normalized_model)):
            return category

    if (
        device_type is not None
        and not isinstance(device_type, bool)
        and (category := _INT_TYPE_TO_CATEGORY.get(device_type))
    ):
        return category

    if device_type_hex:
        return get_device_category(device_type_hex)

    return DeviceCategory.UNKNOWN


def is_light_category(category: DeviceCategory) -> bool:
    """Check if category is any type of light."""
    return category in (DeviceCategory.LIGHT, DeviceCategory.FAN_LIGHT)


def is_sensor_category(category: DeviceCategory) -> bool:
    """Check if category is any type of sensor."""
    return category in (DeviceCategory.BODY_SENSOR, DeviceCategory.DOOR_SENSOR)


def is_switch_category(category: DeviceCategory) -> bool:
    """Check if category is switch or outlet."""
    return category in (DeviceCategory.SWITCH, DeviceCategory.OUTLET)
