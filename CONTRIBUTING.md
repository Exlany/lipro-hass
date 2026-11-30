# Contributing to Lipro Smart Home / 参与贡献

Thank you for your interest in contributing to the Lipro Smart Home integration for Home Assistant!
感谢你参与 Lipro 智能家居 Home Assistant 集成的共建！

## Quick Navigation / 快速导航

| Goal / 目标 | Document / 文档 |
| --- | --- |
| Full documentation map / 文档总索引 | [docs/README.md](docs/README.md) |
| Architecture & change boundaries / 架构改动边界 | [docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md) |
| Current code topology / 当前代码架构 | [docs/developer_architecture.md](docs/developer_architecture.md) |
| Troubleshooting & support / 排障与支持 | [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) · [SUPPORT.md](SUPPORT.md) |
| Private security reporting / 私密安全上报 | [SECURITY.md](SECURITY.md) |
| Maintainer release runbook / 维护者发版手册 | [docs/MAINTAINER_RELEASE_RUNBOOK.md](docs/MAINTAINER_RELEASE_RUNBOOK.md) |

## Environment & Version Baseline / 开发环境与版本基线

### Prerequisites / 前置依赖

- **Python:** `3.14.2+` (CI and tooling target the `3.14` series)
- **Package manager:** [uv](https://docs.astral.sh/uv/)
- **Home Assistant baseline:** `2026.10.4` (canonical source in `hacs.json`, mirrored in `pyproject.toml`)
- **Git**

> Note: GitHub Actions skips HACS validation on private repositories or private forks because HACS only validates public GitHub repositories.
> 说明：由于 HACS 仅支持公开 GitHub 仓库，私有仓库或私有 Fork 上 CI 会自动跳过 HACS 校验。

### Setup & Local Development / 初始化与本地运行

1. **Clone the repository / 克隆仓库**
   ```bash
   git clone https://github.com/Exlany/lipro-hass.git
   cd lipro-hass
   ```

2. **Install dependencies and hooks / 安装依赖与钩子**
   ```bash
   ./scripts/setup
   ```
   Runs `uv sync --frozen --extra dev` and installs `pre-commit` hooks.
   自动执行 `uv sync --frozen --extra dev` 并安装 `pre-commit` 钩子。

3. **Start a local Home Assistant instance / 启动本地 Home Assistant**
   ```bash
   ./scripts/develop
   ```
   Refreshes only `config/custom_components/lipro` (leaving other custom components untouched) and launches Home Assistant at `http://localhost:8123`.
   仅刷新 `config/custom_components/lipro`（保留其他自定义集成），并在 `http://localhost:8123` 启动服务。

   For a non-destructive smoke check / 非破坏性冒烟检查：
   ```bash
   LIPRO_DEVELOP_SMOKE_ONLY=1 ./scripts/develop
   ```

## Fast Contribution Loop / 高效贡献流程

1. Run `./scripts/setup`.
2. Make focused changes and run targeted tests: `uv run pytest -q <targeted-tests>`.
3. Run static checks before opening a PR: `uv run ruff check . && uv run ruff format --check . && uv run mypy`.
4. Run the full CI-equivalent suite when modifying shared runtime, protocol, control, or release paths.

## Code Quality & Testing / 代码规范与测试

### Linting, Formatting & Type Checking / 静态检查与格式化

We use [Ruff](https://docs.astral.sh/ruff/) and `mypy`:

```bash
# Quick local static, translation, Markdown, and security checks / 本地快速静态与安全检查
./scripts/lint

# Full local CI-equivalent matrix / 完整本地校验矩阵
./scripts/lint --full

# Individual commands / 单项命令
uv run ruff check . --fix
uv run ruff format .
uv run mypy
```

- Use type hints for function parameters and return values.
- `./scripts/lint` is a convenient local helper; the canonical CI contract is defined by the explicit `uv run ...` commands below.
- To include dev dependencies in local `pip-audit`, set `PIP_AUDIT_INCLUDE_DEV=1`.

### Running Tests / 运行测试

```bash
# Full test suite with 95% coverage gate (matches CI) / 全量测试与 95% 覆盖率门禁（与 CI 一致）
uv run pytest tests/ -v --ignore=tests/benchmarks \
  --cov=custom_components/lipro --cov-fail-under=95 \
  --cov-report=json --cov-report=xml --cov-report=term-missing

# Changed-file coverage gate / 变更文件覆盖率校验
git diff --name-only --diff-filter=AMRT HEAD^...HEAD > .coverage-changed-files
uv run python scripts/coverage_diff.py coverage.json --minimum 95 \
  --changed-files .coverage-changed-files --changed-minimum 95

# Quick local run without coverage / 本地快速测试
uv run pytest tests/

# Focused diagnostics tests / 诊断定向测试
uv run pytest -q -x tests/core/test_diagnostics_config_entry.py

# Focused protocol / auth / control regression / 协议、认证与控制面定向回归
uv run pytest -q \
  tests/core/api/test_protocol_contract_matrix.py \
  tests/core/test_auth.py \
  tests/flows/test_flow_schemas.py \
  tests/flows/test_config_flow_user.py \
  tests/flows/test_config_flow_reauth.py \
  tests/flows/test_config_flow_reconfigure.py \
  tests/flows/test_options_flow.py \
  tests/core/test_coordinator_entry.py
```

### CI Contract Summary / CI 校验项说明

| Lane | Commands & Scope / 命令与范围 |
| --- | --- |
| **Lint** | `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run python scripts/check_translations.py`, `uv run python scripts/check_markdown_links.py` |
| **Tests & Coverage** | Full `pytest` (excluding benchmarks) with `>= 95%` total and changed-file coverage, plus `scripts/refactor_tools.py --coverage-json coverage.json --minimum-coverage 95` |
| **Security** | Blocking runtime `pip-audit` on every PR; tagged releases also enforce `CodeQL` with zero open alerts |
| **Shell Scripts** | `shellcheck install.sh scripts/develop scripts/lint scripts/setup` when shell scripts change |
| **Benchmarks** | PRs run the smoke subset (`test_command_benchmark.py`, `test_mqtt_benchmark.py`, `test_device_refresh_benchmark.py`); full benchmarks run via `workflow_dispatch` |
| **Metadata** | HACS and Hassfest validation in GitHub Actions |

> Note: `scripts/check_architecture_policy.py --check` and `scripts/check_file_matrix.py --check` are local inventory helpers that skip governance-backed rules when `.governance/` is absent; do not count skipped checks as full architecture verification.

### Minimum Validation by Change Type / 按改动类型的最小验证

- **Docs only / 仅文档改动：** Run `uv run python scripts/check_markdown_links.py` and verify commands/versions match tracked config files.
- **Translations / 翻译文案改动：** Run `uv run python scripts/check_translations.py`.
- **Code or architecture / 代码或架构改动：** Run `ruff`, `mypy`, and affected `pytest` slices (or full suite for shared core changes).
- **Release workflow / 发布链路改动：** Review `.github/workflows/release.yml`, run installer/application tests, and verify release gates via `workflow_dispatch` with `publish_assets=false` before publishing.

## Documentation Maintenance / 文档同步约定

- Keep `README.md` and `README_zh.md` equivalent in user-facing content.
- Keep user docs focused on installation, configuration, and troubleshooting—avoid leaking internal governance jargon into user-facing pages.
- When updating public entrypoints or workflows, sync `docs/README.md`, `docs/TROUBLESHOOTING.md`, and affected templates together.

## Submitting a Pull Request / 提交 Pull Request

1. Create a feature branch: `git checkout -b feat/my-change`
2. Write clear commits following [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat`: New feature / 新功能
   - `fix`: Bug fix / 缺陷修复
   - `docs`: Documentation / 文档更新
   - `refactor`: Code refactoring / 代码重构
   - `test`: Tests / 测试补充
   - `style`: Formatting / 代码格式
   - `chore`: Maintenance / 日常维护
3. Add or update tests and documentation as needed.
4. Fill out `.github/pull_request_template.md` with clear scope, risk/impact, and the exact validation commands you ran.

> **Review Expectations / 评审说明:** This is a single-maintainer project; reviews and issue triage are asynchronous and best effort. Providing clear scope and reproducible test evidence helps speed up review.

## Community & Reporting / 社区与问题反馈

- **Code of Conduct / 行为准则:** Please follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- **Bugs & Features / 缺陷与需求:** Check [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) and [SUPPORT.md](SUPPORT.md) first, then open an issue using the matching template.
- **Security Vulnerabilities / 安全漏洞:** Never open a public issue—follow [SECURITY.md](SECURITY.md).
