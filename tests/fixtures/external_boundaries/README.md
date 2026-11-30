# External Boundary Fixtures

本目录用于外部边界契约（External Boundary）与漂移检测测试：

- `share_worker/`：匿名分享上传载荷与轻量回退契约
- `support_payload/`：Home Assistant 服务与排障支持载荷契约
- `firmware/`：内置固件认证数据与远端建议载荷样本
- `diagnostics_capabilities/`：外部诊断接口载荷样本

## 占位符约定

- `__INTEGRATION_VERSION__`：测试加载时自动替换为当前集成版本
- `<generated_at>`：运行时动态生成时间占位符
- `<timestamp>`：运行时错误时间戳占位符
