# Protocol Replay Fixtures

本目录存放协议回放测试（Protocol Replay）的场景清单，用于通过正式公开路径验证 REST 与 MQTT 协议契约。

## 规则

- 每个回放场景仅记录编排元数据（`authority_path`、`family`、`version`、`seed`、`clock_baseline`、`assertion_families`）。
- 当权威载荷已存在于 `tests/fixtures/api_contracts/` 或 `tests/fixtures/protocol_boundary/` 时，清单只做引用，不复制第二份载荷真源。
- 回放测试统一通过正式 `LiproProtocolFacade` / `core/protocol/boundary/*` 公开路径执行，不绕过边界层。
- 遥测断言直接复用正式 exporter 输出，不单独定义第二套遥测口径。
- 更新 `mqtt/` 或 `rest/` 下的回放清单时，需同步更新 `tests/integration/test_protocol_replay_harness.py` 及对应协议测试。

## 目录结构

- `rest/`：REST 回放场景（含 `mqtt-config`、`device-list`、`device-status`、`mesh-group-status`）
- `mqtt/`：MQTT 回放场景（含 `topic`、`message-envelope`、`properties`）
