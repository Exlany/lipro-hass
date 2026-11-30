# Security Policy / 安全策略

## English

### Supported Versions

| Release / Install Channel | Support Status |
| --- | --- |
| Latest tagged release | Supported |
| HACS install matching the latest tagged release | Supported |
| Older tagged releases | Best effort |
| `main` branch / preview installs (`ARCHIVE_TAG=main`, mirrors) | Best effort (not recommended for production) |

- **Minimum Home Assistant version:** `2026.10.4` (defined in `hacs.json`, mirrored in `pyproject.toml`).
- **Runtime dependency bounds:** Declared in `pyproject.toml` and `custom_components/lipro/manifest.json`.
- **Verified installs:** Shell and manual installs should use verified GitHub Release assets (`install.sh`, release `.zip`, and `SHA256SUMS`).

### Release Verification & Security Gates

Published releases include `SHA256SUMS`, SPDX `SBOM`, GitHub artifact attestations (build provenance), keyless `cosign` signature bundles, a blocking runtime `pip-audit` check, and a fail-closed `CodeQL` scan on the release tag. If a required scan fails or open security alerts remain, the release is blocked.

### Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

- **Preferred channel:** [GitHub Private Vulnerability Reporting](https://github.com/Exlany/lipro-hass/security/advisories/new) (policy page: [Security Policy](https://github.com/Exlany/lipro-hass/security/policy)).
- If GitHub's private reporting UI is unavailable in your account or environment, keep the details private rather than posting them publicly.
- For non-security bugs or usage questions, use [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) and [SUPPORT.md](SUPPORT.md).

Please include in your report:

- Affected integration version, Home Assistant version, and installation method
- Reproduction or detection steps
- Impact and severity assessment
- Relevant redacted logs, alerts, or command output
- Any known workaround or mitigation

### Disclosure Process & Response Targets

1. Submit the report privately before any public disclosure.
2. Allow time for reproduction, remediation, and a coordinated release through standard CI and release security gates (see [docs/MAINTAINER_RELEASE_RUNBOOK.md](docs/MAINTAINER_RELEASE_RUNBOOK.md)).
3. Coordinate public disclosure and changelog notes once a fix is ready.

- **Initial acknowledgement target:** Within 7 days
- **Status updates:** Roughly every 14 days while remediation is active

### Maintenance & Continuity Model

This repository is maintained by a single maintainer listed in `.github/CODEOWNERS` on a best-effort basis, with no backup delegate currently designated. If the maintainer becomes unavailable, new tagged releases are paused while private vulnerability reporting and public issue intake remain open. Release custody only transfers when explicitly recorded in both `.github/CODEOWNERS` and [docs/MAINTAINER_RELEASE_RUNBOOK.md](docs/MAINTAINER_RELEASE_RUNBOOK.md).

---

## 中文

### 支持范围

| 版本 / 安装渠道 | 支持状态 |
| --- | --- |
| 最新正式标签版本（Tagged Release） | 正式支持 |
| 与最新标签一致的 HACS 安装 | 正式支持 |
| 较早的历史标签版本 | 尽力支持（Best effort） |
| `main` 分支或预览安装（`ARCHIVE_TAG=main`、镜像源等） | 尽力支持（不建议用于生产环境） |

- **最低 Home Assistant 版本：** `2026.10.4`（以 `hacs.json` 为准，与 `pyproject.toml` 同步）。
- **运行时依赖范围：** 由 `pyproject.toml` 与 `custom_components/lipro/manifest.json` 共同声明。
- **可验证安装：** 使用脚本或手动安装时，建议通过已校验的 GitHub Release 资产（`install.sh`、发布压缩包与 `SHA256SUMS`）进行安装。

### 发布安全校验

正式发布版本均附带 `SHA256SUMS` 校验文件、SPDX 格式 `SBOM`、GitHub 构建溯源证明（Artifact Attestation）、无密钥 `cosign` 签名包，并在发布标签上强制执行运行时 `pip-audit` 与 `CodeQL` 扫描。若安全检查失败或存在未解决的安全告警，发布流程会自动阻断。

### 漏洞报告方式

发现安全漏洞时，请**切勿**直接提交公开的 GitHub Issue。

- **首选通道：** 通过 [GitHub 私密漏洞报告入口](https://github.com/Exlany/lipro-hass/security/advisories/new) 提交（安全策略页：[Security Policy](https://github.com/Exlany/lipro-hass/security/policy)）。
- 如果当前账号或环境无法访问 GitHub 私密报告页面，请继续保密，切勿在公开 Issue 中披露漏洞细节。
- 非安全类的普通故障或使用问题，请参阅 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) 与 [SUPPORT.md](SUPPORT.md)。

提交报告时建议附带以下信息：

- 受影响的集成版本、Home Assistant 版本及安装方式
- 漏洞触发、复现或检测步骤
- 影响范围与严重程度评估
- 脱敏后的相关日志、告警或命令输出
- 已知的临时规避或缓解方案

### 披露流程与响应预期

1. 在公开披露前，请先通过私密渠道提交漏洞报告。
2. 留出合理时间以便复现、修复，并通过常规 CI 与发布安全门禁完成协调发版（维护者流程见 [docs/MAINTAINER_RELEASE_RUNBOOK.md](docs/MAINTAINER_RELEASE_RUNBOOK.md)）。
3. 修复就绪后，同步发布安全公告与更新日志。

- **首次确认目标：** 7 天内
- **修复进度更新：** 修复期间尽量每 14 天同步一次

### 维护与连续性说明

本仓库目前由 `.github/CODEOWNERS` 中列出的单一维护者以尽力而为（Best effort）方式维护，暂无指定备用维护者。若维护者暂时不可用，将暂停新的正式版本发布，同时保持私密漏洞上报与公开 Issue 通道畅通；发布权仅在 `.github/CODEOWNERS` 与 [docs/MAINTAINER_RELEASE_RUNBOOK.md](docs/MAINTAINER_RELEASE_RUNBOOK.md) 同步明确更新后才会移交。
