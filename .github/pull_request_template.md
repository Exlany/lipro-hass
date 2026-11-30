## Summary / 变更概述
<!-- Briefly explain what changed and why. / 简述本次改动内容与原因。 -->

> If this PR touches protocol, runtime, control, external-boundary, or governance layers, explain how it aligns with [docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](../docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md).
> 若本次改动涉及协议、运行、控制、外部边界或文档治理层，请说明与 [docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](../docs/CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md) 的对应关系。

## Scope & Impact / 影响范围与风险
- **Affected area / 影响模块:**
- **Changed files or surfaces / 涉及文件或接口:**
- **User or maintainer impact / 用户或维护者影响:**
- **Risk & rollback notes / 风险与回滚说明:**
- **Security / 安全说明:**
  - [ ] Does not contain security-sensitive details / 不涉及安全敏感细节
  - [ ] Security-sensitive details are handled privately via [SECURITY.md](../SECURITY.md) / 安全敏感内容已按 [SECURITY.md](../SECURITY.md) 私密处理

## Verification Checklist / 验证清单
- [ ] **Lint & Types:** `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`
- [ ] **Translations & Links:** `uv run python scripts/check_translations.py`, `uv run python scripts/check_markdown_links.py`
- [ ] **Tests & Coverage:** `uv run pytest tests/ -v --ignore=tests/benchmarks --cov=custom_components/lipro --cov-fail-under=95` (plus `scripts/coverage_diff.py` and `scripts/refactor_tools.py` for runtime changes)
- [ ] **Shell Scripts (if changed):** `shellcheck install.sh scripts/develop scripts/lint scripts/setup`
- [ ] **Benchmarks (if performance changed):** smoke subset via `tests/benchmarks/`
- [ ] **Docs Synced:** Paired docs (`README.md`/`README_zh.md`, `docs/`, templates) updated if public behavior or workflows changed
- [ ] **Privacy:** Confirmed no credentials, tokens, or unredacted personal data in logs, diagnostics, or fixtures

## Validation Commands & Results / 验证命令与结果
<!-- List the exact commands executed and summarize the results (note any skipped checks explicitly). / 列出实际执行的验证命令与结果摘要（如有跳过项请如实说明）。 -->

```bash
uv run ...
```
