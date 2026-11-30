# Lipro 文档导航

本仓库文档按读者角色分层组织。如果你是首次使用本集成，建议直接从根目录的 [README_zh.md](../README_zh.md)（或 [README.md](../README.md)）开始。

## 按场景快速查找

| 你想做什么 | 推荐入口 | 说明 |
| --- | --- | --- |
| 安装、配置与日常使用 | [README_zh.md](../README_zh.md) / [README.md](../README.md) | 包含初次登录与选择要导入的设备 |
| 排障、开启日志与导出诊断 | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | 常见故障自查与诊断信息收集 |
| 提问、反馈与支持渠道 | [SUPPORT.md](../SUPPORT.md) | 问题反馈方式与建议附带的上下文 |
| 参与开发与提交 PR | [CONTRIBUTING.md](../CONTRIBUTING.md) | 本地开发环境、测试与 CI 校验规范 |
| 确认代码改动边界与验证方式 | [CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md](CONTRIBUTOR_ARCHITECTURE_CHANGE_MAP.md) | 各模块职责边界、禁止项与对应测试 |
| 了解目标架构与当前代码结构 | [NORTH_STAR_TARGET_ARCHITECTURE.md](NORTH_STAR_TARGET_ARCHITECTURE.md)、[developer_architecture.md](developer_architecture.md) | 前者定义长期目标，后者说明当前分层 |
| 查阅历史架构决策 | [adr/README.md](adr/README.md) | 长期保留的架构决策记录（ADR） |
| 报告安全漏洞 | [SECURITY.md](../SECURITY.md) | 私密漏洞披露渠道与发布安全说明 |
| 维护者发版操作 | [MAINTAINER_RELEASE_RUNBOOK.md](MAINTAINER_RELEASE_RUNBOOK.md) | 仅面向维护者的发布与核验手册 |

## 文档维护约定

- `README.md` 与 `README_zh.md` 保持核心信息完全同步。
- 用户文档聚焦安装、配置与排障，不混入内部治理流程或开发黑话。
- 站内文档均使用相对路径链接，修改后需通过 `uv run python scripts/check_markdown_links.py` 校验。
