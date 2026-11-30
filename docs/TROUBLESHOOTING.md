# Troubleshooting Guide / 故障排查指南

This guide helps you diagnose common issues with the Lipro Smart Home integration before opening an issue.
本指南帮助你快速定位 Lipro 智能家居集成的常见问题，并在提交反馈前收集有效诊断信息。

- **Minimum supported Home Assistant version / 最低支持版本：** `2026.10.4`
- **Support channels / 反馈渠道：** [SUPPORT.md](../SUPPORT.md)
- **Security issues / 安全漏洞：** Do not open a public issue; follow [SECURITY.md](../SECURITY.md). / 请勿公开提交，按 [SECURITY.md](../SECURITY.md) 私密上报。

## Before Opening an Issue / 提交问题前的准备

1. Confirm your **Lipro integration version**, **Home Assistant version**, and **installation method** (HACS, install script, or manual).
   确认你的 **Lipro 集成版本**、**Home Assistant 版本** 以及 **安装方式**（HACS、安装脚本或手动安装）。
2. Enable debug logging and reproduce the issue once.
   开启调试日志并复现一次问题。
3. Download **Home Assistant Diagnostics** from the Lipro integration page (**Settings → Devices & Services → Lipro Smart Home → `⋮` → Download diagnostics**).
   在集成页面下载 **Home Assistant 诊断信息**（**设置 → 设备与服务 → Lipro Smart Home → `⋮` → 下载诊断信息**）。

### Enabling Debug Logging / 开启调试日志

Add the following to your `configuration.yaml` and restart Home Assistant (or toggle debug logging directly from the integration card):
在 `configuration.yaml` 中添加以下配置并重启 Home Assistant（也可直接在集成卡片中开启调试日志）：

```yaml
logger:
  default: info
  logs:
    custom_components.lipro: debug
```

## Common Issues / 常见问题

### Login or Authentication Failed / 登录或认证失败

- Verify that your phone number, password, and region still work in the official Lipro app.
  先在官方 Lipro App 中确认手机号、密码及区域可正常登录。
- If you changed your password, use **Reconfigure** on the integration card instead of deleting and re-adding the integration.
  如果修改过密码，请在集成卡片点击 **重新配置** 更新凭据，无需删除集成。
- If re-authentication keeps failing, attach the redacted diagnostics export (including any `failure_summary` or `failure_entries` fields).
  若重新认证仍失败，请附带脱敏后的诊断导出文件（保留其中的 `failure_summary` 与 `failure_entries` 字段）。

### Devices Not Appearing / 未发现设备

- Confirm the device is already paired and visible in the Lipro app.
  确认设备已在 Lipro App 中完成配网并正常显示。
- If you selected devices during setup, add the new device's serial number under **Device serial numbers** in the advanced settings.
  如果初次配置时选择了设备，请在高级设置的 **设备序列号** 中加入新设备的序列号。
- Call the `lipro.refresh_devices` service or reload the integration after adding new hardware.
  新增硬件后，调用 `lipro.refresh_devices` 服务或重载集成。
- Check your **Advanced Settings → Device Filters** (Home, Model, Wi-Fi SSID, Device ID) to make sure the device was not filtered out.
  检查 **高级设置 → 设备过滤**（家庭、型号、Wi-Fi SSID、设备 ID），确认设备未被误过滤。
- Gateway devices act as bridges only and do not create standalone Home Assistant entities.
  网关设备仅作桥接用途，不会单独生成 Home Assistant 实体。

### Slow or Stale State Updates / 状态更新延迟或不同步

- Keep **MQTT real-time updates** enabled in integration options; cloud polling acts as a fallback when MQTT is disconnected.
  建议在集成选项中保持 **启用 MQTT 实时更新**；MQTT 断开时系统会自动回退到云端轮询。
- Verify the device responds normally in the Lipro app and that your integration session has not expired.
  确认设备在 Lipro App 中响应正常，且集成账号未出现认证过期提示。
- If state drift persists, share your diagnostics and note whether the issue occurs on cloud polling, MQTT push, or entity control.
  若状态仍长期不同步，请附带诊断信息，并说明问题发生在云端轮询、MQTT 推送还是控制下发阶段。

### Firmware / OTA Updates / 固件更新问题

- Certified firmware metadata comes from the bundled `custom_components/lipro/firmware_support.json`.
  已认证的固件信息来自集成内置的 `custom_components/lipro/firmware_support.json`。
- Uncertified firmware updates may still appear on `update` entities, but installing them requires clicking **Install** a second time within the confirmation window.
  未认证的固件更新也可能在 `update` 实体中显示，但需在确认时间内再次点击 **安装** 才会执行。
- If an OTA status looks wrong, include the firmware entity's attributes alongside your diagnostics.
  如果固件状态显示异常，请一并提供该固件实体的属性与诊断文件。

## Advanced Diagnostics Services / 高级诊断服务

Standard Home Assistant diagnostics are sufficient for most bug reports. Only use the debug-mode services below if standard diagnostics do not explain the issue or a maintainer asks for deeper runtime traces:
大多数问题提供标准诊断信息即可。仅当标准诊断不足以定位问题，或维护者要求进一步排查时，再在 **高级设置** 中开启 **调试模式** 并使用以下服务：

- `lipro.get_developer_report`: Exports a locally redacted runtime diagnostics report (keeps vendor identifiers like `iotName` and local names for debugging).
  导出本地脱敏运行诊断报告（保留 `iotName` 等厂商标识与本地名称便于核对设备）。
- `lipro.submit_developer_feedback`: Uploads a sanitized developer diagnostics report with an optional note (user-defined device/room/panel/IR names are anonymized).
  一键上传脱敏后的开发者诊断反馈，可附带文字备注（设备、房间、面板、红外等自定义名称会自动匿名化）。
- `lipro.get_anonymous_share_report`: Previews the exact anonymized payload before enabling or submitting anonymous sharing.
  预览匿名分享上报的具体内容。
- Protocol probes (`lipro.query_command_result`, `lipro.get_city`, `lipro.query_user_cloud`, `lipro.fetch_body_sensor_history`, `lipro.fetch_door_sensor_history`): Narrow debug-mode-only inspection services.
  协议探测服务（仅在调试模式下可用，用于定向排查云端接口行为）。

## Privacy & What Is Safe to Share / 隐私与分享安全

- Home Assistant diagnostics exports are **automatically redacted**.
  Home Assistant 导出的诊断信息会**自动脱敏**。
- Developer feedback uploads retain vendor/model diagnosis identifiers needed for debugging while anonymizing custom labels (device, room, panel, and IR names).
  开发者反馈上传时仅保留排障必需的厂商/型号标识，并自动匿名化自定义名称。
- **Never** paste plaintext passwords, raw tokens, or private security findings into public issues.
  **切勿**在公开 Issue 中粘贴明文密码、原始 Token 或安全漏洞细节。
