# Lipro Developer Architecture

> Overview of the current code layout, formal architectural roots, and layer boundaries.

## Module Map

| Area | Path | Responsibility |
| --- | --- | --- |
| Integration entry | `custom_components/lipro/__init__.py` | Thin adapter wiring control and runtime |
| Protocol root | `custom_components/lipro/core/protocol/facade.py` | `LiproProtocolFacade` — sole protocol root |
| REST facade | `custom_components/lipro/core/api/rest_facade.py` | REST protocol collaborators |
| MQTT facade | `custom_components/lipro/core/protocol/mqtt_facade.py` | MQTT protocol collaborators |
| Runtime root | `custom_components/lipro/core/coordinator/coordinator.py` | `Coordinator` — sole runtime orchestration root |
| Runtime services | `custom_components/lipro/core/coordinator/services/` | Polling, protocol, auth, telemetry, and refresh services |
| Domain truth | `custom_components/lipro/core/device/`, `custom_components/lipro/core/capability/` | Device aggregates and capability registry |
| Control plane | `custom_components/lipro/control/` | Lifecycle, routing, runtime access, diagnostics, system health |
| Service adapters | `custom_components/lipro/services/` | HA service schemas, execution facade, and helpers |
| Contributor docs | [CONTRIBUTING.md](../CONTRIBUTING.md), [CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md) | Workflow, CI contract, and change boundaries |

## Architectural Planes

### Protocol Plane

- `LiproProtocolFacade` is the sole formal protocol root.
- REST and MQTT modules act as collaborators under the protocol plane, never as alternate roots.
- Vendor payload normalization and auth/rate-limit recovery stay contained at the protocol boundary.

### Runtime Plane

- `Coordinator` is the sole formal runtime orchestration root.
- Collaborators under `core/coordinator/runtime/` own state refresh, command confirmation, and MQTT state ingress.
- Entities, services, and platform adapters must not bypass runtime write paths.

### Domain Plane

- `LiproDevice` serves as the device aggregate facade.
- `CapabilityRegistry` and domain models own capability truth.
- Platform modules (`light.py`, `fan.py`, `cover.py`, etc.) project domain truth into Home Assistant entities without redefining it.

### Control Plane

- `custom_components/lipro/control/` is the formal home for entry lifecycle, service routing, runtime access, diagnostics, and system health.
- Root integration files (`__init__.py`, `config_flow.py`, `diagnostics.py`, `system_health.py`) remain thin adapters.
- `custom_components/lipro/services/execution.py` is the formal service execution facade; `services/` provides declarations and helpers rather than a second control root.

### Assurance Plane

- `tests/` and `scripts/` enforce behavioral, contract, translation, and link quality gates.
- Local scratch or retired governance directories are excluded from the release tree.

## Key Root-Level Support Modules

- `custom_components/lipro/runtime_infra.py`: Shared runtime bootstrap and listener ownership
- `custom_components/lipro/runtime_types.py`: Typed runtime contracts
- `custom_components/lipro/service_types.py`: Shared service-facing typed contracts
- `custom_components/lipro/entry_auth.py`: Config-entry authentication and bootstrap helpers

## Non-Regression Rules

- Do not reintroduce legacy compatibility names (`LiproClient`, `LiproMqttClient`, `raw_client`).
- Do not let platform or entity modules access protocol internals or coordinator private state directly.
- Do not move business logic into root Home Assistant thin adapter modules.
- Do not bypass `custom_components/lipro/services/execution.py` or `RuntimeAccess`.

## Local Verification Commands

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run python scripts/check_translations.py
uv run python scripts/check_markdown_links.py
uv run pytest -q --ignore=tests/benchmarks
```

> Optional local helpers: `uv run python scripts/check_architecture_policy.py --check` and `uv run python scripts/check_file_matrix.py --check` skip governance-backed checks when `.governance/` is absent; rely on unit/integration tests and code review for boundary verification.

## Related Documents

- [NORTH_STAR_TARGET_ARCHITECTURE.md](NORTH_STAR_TARGET_ARCHITECTURE.md)
- [CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md)
- [adr/README.md](adr/README.md)
- [README.md](../README.md) / [README_zh.md](../README_zh.md)
