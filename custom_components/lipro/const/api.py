"""Core constants for Lipro API."""

from __future__ import annotations

from typing import Final

# API endpoints
SMART_HOME_API_URL: Final = "https://api-hilbert.lipro.com"
IOT_API_URL: Final = "https://api-mlink.lipro.com"

# Signing keys / merchant code mandated by the upstream vendor protocol.
# These are compatibility constants extracted from the official app contract,
# not deploy-time secrets managed by Home Assistant users.
SMART_HOME_SIGN_KEY: Final = "*Hilbert$@q9g"
IOT_SIGN_KEY: Final = "19ff9eb20f818bc45ab216d0d67f"
MERCHANT_CODE: Final = "LP0002"

# API paths - Smart Home
PATH_LOGIN: Final = "/v1/user/token/login-by-password.do"
PATH_LOGIN_FLYME_CODE: Final = "/v1/user/token/get.do"
FLYME_OAUTH_AUTHORIZE_URL: Final = (
    "https://open-api.flyme.cn/oauth/authorize"
    "?response_type=code&scope=uc_basic_info"
    "&client_id=LABG5jq09SHTWfjOSKr5&redirect_uri=http://www.meizu.com"
)
PATH_REFRESH_TOKEN: Final = "/v1/user/token/refresh.do"
PATH_FETCH_DEVICES: Final = "/v1/user/index.do"
PATH_GET_PRODUCT_CONFIGS: Final = "/v1/iot/product/index/list.do"
PATH_QUERY_PRODUCT_FAQ: Final = "/v1/iot/product/faq/list.do"
PATH_GET_PHYSICAL_MODELS: Final = "/v1/iot/physical/model/list.do"
PATH_GET_CLOUD_CONFIG: Final = "/v1/cloud/config/get.do"
PATH_GET_ROOMS: Final = "/v1/user/room/list.do"
PATH_GET_ACCOUNT_INFO: Final = "/v1/user/token/get-account-info.do"
PATH_QUERY_GROUP_MERGE_INFO: Final = "/v1/user/group/merge/info.do"

# API paths - IoT
PATH_SEND_COMMAND: Final = "/app/oauth/api/v1/user/control/device/command.do"
PATH_SEND_GROUP_COMMAND: Final = (
    "/app/oauth/api/v2/user/control/device/group/command.do"
)
PATH_QUERY_DEVICE_STATUS: Final = "/app/oauth/api/v1/user/query/devices/state.do"
PATH_QUERY_MESH_GROUP_STATUS: Final = (
    "/app/oauth/api/v2/user/query/devices/group/state.do"
)
PATH_QUERY_CONNECT_STATUS: Final = (
    "/app/oauth/api/v1/user/query/devices/connect-state.do"
)
PATH_QUERY_OUTLET_POWER: Final = "/app/oauth/api/v1/user/query/device/power-info.do"
PATH_QUERY_COMMAND_RESULT: Final = (
    "/app/oauth/api/v1/user/control/device/query-command-result.do"
)
PATH_GET_CITY: Final = "/app/oauth/api/v1/loc/getCity.do"
PATH_QUERY_USER_CLOUD: Final = "/app/oauth/api/v1/user/query/query-user-cloud.do"
PATH_QUERY_OTA_INFO: Final = "/app/oauth/api/v1/user/query/device/ota-version.do"
PATH_QUERY_OTA_INFO_V2: Final = "/app/oauth/api/v2/user/query/device/ota-version.do"
PATH_QUERY_OTA_PROGRESS: Final = (
    "/app/oauth/api/v1/user/query/device/ota-progress.do"
)
PATH_QUERY_DEVICE_OTA_TIME: Final = (
    "/app/oauth/api/v1/user/query/query-device-ota-time.do"
)
PATH_QUERY_CONTROLLER_OTA: Final = "/app/oauth/api/v1/ble/list.do"
PATH_QUERY_TIMER_CONTROL: Final = (
    "/app/oauth/api/v1/user/query/device/query-timer-control.do"
)
PATH_QUERY_GROUP_LIGHT_RHYTHM: Final = (
    "/app/oauth/api/v2/user/query/device/group/light-rhythm.do"
)
PATH_QUERY_USER_COMMON: Final = "/app/oauth/api/v2/user/query/user/common.do"
PATH_QUERY_RC_LIST: Final = "/app/oauth/api/v1/user/query/devices/rc-list.do"
PATH_UPDATE_RC: Final = "/app/oauth/api/v1/user/remote/control/update.do"
PATH_UPDATE_PANEL: Final = "/app/oauth/api/v1/user/panel/update.do"
PATH_FETCH_BODY_SENSOR_HISTORY: Final = (
    "/app/oauth/api/v1/user/query/device/human-sensor-info.do"
)
PATH_FETCH_DOOR_SENSOR_HISTORY: Final = (
    "/app/oauth/api/v1/user/query/device/door-sensor-info.do"
)

# API paths - Timing Tasks
PATH_SCHEDULE_ADD: Final = (
    "/app/oauth/api/v1/user/control/device/schedule/addOrUpdate.do"
)
PATH_SCHEDULE_DELETE: Final = "/app/oauth/api/v1/user/control/device/schedule/delete.do"
PATH_SCHEDULE_GET: Final = "/app/oauth/api/v1/user/control/device/schedule/get.do"
PATH_BLE_SCHEDULE_ADD: Final = (
    "/app/oauth/api/v1/user/control/device/bleSchedule/addOrUpdate.do"
)
PATH_BLE_SCHEDULE_DELETE: Final = (
    "/app/oauth/api/v1/user/control/device/bleSchedule/delete.do"
)
PATH_BLE_SCHEDULE_GET: Final = (
    "/app/oauth/api/v1/user/control/device/bleSchedule/get.do"
)

# HTTP headers
HEADER_CONTENT_TYPE: Final = "Content-Type"
HEADER_CACHE_CONTROL: Final = "Cache-Control"
HEADER_USER_AGENT: Final = "User-Agent"
HEADER_ACCESS_TOKEN: Final = "i-access-token"
HEADER_MERCHANT_CODE: Final = "merchant-code"
HEADER_NONCE: Final = "nonce"
HEADER_SIGN: Final = "sign"

# User-Agent (matches Android app's OkHttp client)
USER_AGENT: Final = "okhttp/5.3.2"

# Content types
CONTENT_TYPE_FORM: Final = "application/x-www-form-urlencoded"
CONTENT_TYPE_JSON: Final = "application/json"

# Response codes
RESPONSE_SUCCESS: Final = 200
RESPONSE_SUCCESS_CODES: Final = frozenset((0, 200))  # All known success code variants

# Error codes - verified in real API responses and decompiled app constants
# Decompiled `ServerErrorCode` maps offline/not connected to 140004.
ERROR_DEVICE_OFFLINE: Final = 140004
ERROR_DEVICE_OFFLINE_STR: Final = "140004"
# Keep explicit NOT_CONNECTED alias for readability at call sites.
ERROR_DEVICE_NOT_CONNECTED: Final = 140004
ERROR_DEVICE_NOT_CONNECTED_STR: Final = "140004"
# Deprecated but still observed in historical traffic snapshots.
ERROR_DEVICE_OFFLINE_LEGACY: Final = 140003
ERROR_DEVICE_OFFLINE_LEGACY_STR: Final = "140003"
ERROR_DEVICE_NOT_FOUND: Final = 140013
ERROR_DEVICE_NOT_FOUND_STR: Final = "140013"
ERROR_DEVICE_UPDATING: Final = 140014
ERROR_DEVICE_UPDATING_STR: Final = "140014"
ERROR_NO_PERMISSION: Final = 140101  # No permission to view device
ERROR_NO_PERMISSION_STR: Final = "140101"
# Device is temporarily busy, retry later.
ERROR_DEVICE_BUSY: Final = 250001
ERROR_DEVICE_BUSY_STR: Final = "250001"
# Generic invalid parameter / unsupported payload for endpoint
ERROR_INVALID_PARAM: Final = 100000
ERROR_INVALID_PARAM_STR: Final = "100000"
ERROR_AUTH_CODES: Final = frozenset((401, 2001, 2002))  # Authentication errors

# Error codes - from API docs, not yet verified in real responses
# Refresh token expired
ERROR_REFRESH_TOKEN_EXPIRED: Final = frozenset((20002, 1202, "20002", "1202"))

# Token expiry settings
# Note: API does not return expires_in, so we use conservative estimates
# accessToken: estimated 2 hours (7200 seconds)
# refreshToken: estimated 30 days
ACCESS_TOKEN_EXPIRY_SECONDS: Final = 7200  # 2 hours (conservative estimate)
TOKEN_REFRESH_BUFFER: Final = 300  # Refresh accessToken 5 minutes before expiry

# Adaptive adjustment for accessToken
# If 401 errors occur frequently, reduce the estimated expiry time
TOKEN_EXPIRY_MIN: Final = 1800  # Minimum: 30 minutes
TOKEN_EXPIRY_REDUCTION_FACTOR: Final = 0.5  # Reduce by 50% on 401

# Minimum interval between token refreshes to prevent duplicate refresh storms
TOKEN_REFRESH_DEDUP_WINDOW: Final = 5  # seconds

# Request timeout (seconds)
REQUEST_TIMEOUT: Final = 30

# Maximum Retry-After value (seconds) to prevent hanging on malicious/abnormal headers
MAX_RETRY_AFTER: Final = 60

# Maximum rate limit retries (total requests = MAX_RATE_LIMIT_RETRIES + 1)
MAX_RATE_LIMIT_RETRIES: Final = 2

# Maximum MQTT dedup cache entries before forced cleanup
MAX_MQTT_CACHE_SIZE: Final = 500

# Max devices per status query
MAX_DEVICES_PER_QUERY: Final = 100

# Device catalog pagination
DEVICE_LIST_PAGE_SIZE: Final = 100
MAX_DEVICE_LIST_PAGES: Final = 50

# MQTT configuration (Aliyun MQTT)
MQTT_BROKER_HOST: Final = "post-cn-li93yvd5304.mqtt.aliyuncs.com"
MQTT_BROKER_PORT: Final = 8883
MQTT_INSTANCE_ID: Final = "post-cn-li93yvd5304"
MQTT_KEEP_ALIVE: Final = 60
MQTT_QOS: Final = 2  # EXACTLY_ONCE
MQTT_RECONNECT_MIN_DELAY: Final = 1  # seconds
MQTT_RECONNECT_MAX_DELAY: Final = 300  # 5 minutes (was 32s)
MQTT_RECONNECT_JITTER: Final = 0.2  # ±20% random jitter
MQTT_DISCONNECT_NOTIFY_THRESHOLD: Final = 300  # 5 minutes before notifying user

# MQTT credential decryption key extracted from the vendor MQTT client.
# This is a protocol-compatibility constant, not an integration secret.
MQTT_AES_KEY: Final = "fprd#huy1n!&d8d6"

# MQTT topic format
MQTT_TOPIC_PREFIX: Final = "Topic_Device_State"

# API path for MQTT config
PATH_GET_MQTT_CONFIG: Final = (
    "/app/oauth/api/v2/user/control/device/get_aliyun_mqtt_config.do"
)

# Device defaults
DEFAULT_MAX_FAN_GEAR: Final = 6
