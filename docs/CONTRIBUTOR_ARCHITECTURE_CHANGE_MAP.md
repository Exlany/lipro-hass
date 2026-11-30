# Contributor Architecture Change Map / 贡献者架构变更指南

This guide bridges [docs/README.md](README.md) and the deeper architecture authorities ([NORTH_STAR_TARGET_ARCHITECTURE.md](NORTH_STAR_TARGET_ARCHITECTURE.md) and [developer_architecture.md](developer_architecture.md)). Use it to identify **where a change belongs**, **what boundaries must stay intact**, and **which tests to run**.

本页连接 [docs/README.md](README.md) 与深层架构文档（[NORTH_STAR_TARGET_ARCHITECTURE.md](NORTH_STAR_TARGET_ARCHITECTURE.md)、[developer_architecture.md](developer_architecture.md)），帮助你快速确认**代码改在哪里**、**哪些边界不可破坏**以及**改完需运行哪些验证**。

## Change Routing Matrix / 按模块定位改动与验证

| Area / 模块 | Primary Paths / 核心路径 | Typical Scope / 常见改动 | Update Evidence In / 需同步更新 | Focused Validation / 定向验证 |
| --- | --- | --- | --- | --- |
| **Protocol** | `core/protocol/`, `core/api/`, `core/mqtt/` | API/MQTT contracts, retry, transport, auth | [developer_architecture.md](developer_architecture.md), protocol tests | `uv run pytest tests/core/api tests/core/mqtt tests/integration/test_mqtt_coordinator_integration.py -q` |
| **Runtime** | `core/coordinator/` | Polling, confirmation, refresh, lifecycle | Architecture docs, runtime tests | `uv run pytest tests/core/test_control_plane.py tests/core/test_init*.py tests/core/test_system_health.py -q` |
| **Control** | `control/`, `services/` | Service routing, lifecycle, diagnostics, health | Service contracts & tests | `uv run pytest tests/core/test_control_plane.py tests/services/test_services_registry.py tests/core/test_diagnostics.py -q` |
| **External Boundary** | Protocol, diagnostics, sharing, installer, OTA | Redaction, privacy, firmware metadata, install script | Relevant tests, [SECURITY.md](../SECURITY.md) or [SUPPORT.md](../SUPPORT.md) | `uv run pytest tests/core/api/test_response_safety.py tests/core/anonymous_share tests/core/ota/test_firmware_manifest.py tests/scripts -q` |
| **Docs & Tooling** | Root docs, `docs/`, `.github/`, `scripts/` | User/contributor docs, templates, check scripts | Paired docs, script tests | `uv run python scripts/check_markdown_links.py` & `uv run python scripts/check_translations.py` |

## Boundary Rules / 模块边界规则

### 1. Protocol / 协议层

- **Do:** Keep `LiproProtocolFacade` as the sole protocol root. Normalize raw vendor payloads at the protocol boundary before they enter runtime, domain, or entity layers.
- **Don't:** Reintroduce legacy names (`LiproClient`, `LiproMqttClient`, `raw_client`), expose concrete transport classes as public roots, or pass raw vendor payloads past the protocol boundary.

### 2. Runtime / 运行层

- **Do:** Keep `Coordinator` as the sole runtime orchestration root. Extend collaborators through explicit composition and route state, command, and MQTT updates through the runtime service layer.
- **Don't:** Bypass refresh/state write paths, add backdoors into coordinator internals from entities/control, or move runtime state ownership into platform adapters.

### 3. Control / 控制层

- **Do:** Keep `custom_components/lipro/control/` as the formal control plane home, root HA modules (`__init__.py`, `config_flow.py`, `diagnostics.py`, `system_health.py`) as thin adapters, and read runtime state via `RuntimeAccess`.
- **Don't:** Scatter direct `entry.runtime_data` probing across services/diagnostics/flows or create a second control root.

### 4. External Boundaries / 外部边界

- **Do:** Validate and normalize imported/exported payloads at the edge. Preserve automatic redaction, privacy guarantees, and firmware certification contracts.
- **Don't:** Leak unredacted credentials, tokens, or personal labels into logs, diagnostics, or user-facing docs.

### 5. Docs & Tooling / 文档与工具链

- **Do:** Keep `README.md` and `README_zh.md` equivalent, keep user docs practical and jargon-free, and sync paired docs when public behavior changes.
- **Don't:** Let maintainer-only release runbooks replace user-facing entrypoints or leave broken local Markdown links.

## Where to Record Decisions & Evidence / 决策与证据留存

- **Current contracts and layer topology:** [developer_architecture.md](developer_architecture.md)
- **Long-lived architectural decisions:** [adr/README.md](adr/README.md)
- **Behavioral and boundary regressions:** Matching suites under `tests/`
- **Change validation commands and results:** Pull Request description and CI run links

## Minimum Validation Checklist / 最小验证顺序

1. Run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run mypy` for Python changes.
2. Run the targeted `pytest` slice for the affected area (or full suite for shared core changes).
3. Run `uv run python scripts/check_markdown_links.py` for docs changes and `uv run python scripts/check_translations.py` for UI copy changes.
4. Note any skipped local helper checks explicitly (`check_architecture_policy.py` and `check_file_matrix.py` skip governance-backed checks when `.governance/` is absent).

## Guiding Principle / 核心原则

Before merging a structural change, ask one question:

> Does this converge the repository onto one clear architecture mainline, or quietly introduce a second parallel path?
> 这项改动是在收敛到单一清晰的主链，还是在悄悄引入第二条并行路径？
