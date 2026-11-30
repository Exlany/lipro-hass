# Evidence Pack Fixture Rules

- `AI Debug Evidence Pack` 仅从正式数据源采集：遥测导出器（telemetry exporter）、协议回放证据、文档索引与已登记的架构文档。
- 证据包允许保留真实时间戳，用于调试与问题定位。
- `entry_ref` / `device_ref` 等匿名引用需在单次报告内保持稳定，且跨报告不可关联。
- Token、密钥、`password_hash`、`access_key`、`refresh_access_key` 等敏感凭据严禁进入证据包。
- 唯一正式导出入口为 `scripts/export_ai_debug_evidence_pack.py`。
