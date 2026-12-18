# Lipro 智能家居 Home Assistant 集成

[![CI](https://github.com/Exlany/lipro-hass/actions/workflows/ci.yml/badge.svg)](https://github.com/Exlany/lipro-hass/actions/workflows/ci.yml)
[![CodeQL](https://github.com/Exlany/lipro-hass/actions/workflows/codeql.yml/badge.svg)](https://github.com/Exlany/lipro-hass/actions/workflows/codeql.yml)
[![License](https://img.shields.io/github/license/Exlany/lipro-hass?style=flat-square)](LICENSE)

[English](README.md) | 中文 | [更新日志](CHANGELOG.md)

`lipro-hass` 用于将 Lipro 智能家居设备接入 Home Assistant，通过 Lipro 云端服务实现对灯光、窗帘、风扇、开关、插座、浴霸、传感器及固件更新的统一控制与状态同步。

- **最低支持 Home Assistant 版本：** `2026.10.4`
- **当前集成版本：** `1.0.5`

## 核心特性

- **自动设备同步：** 自动拉取 Lipro App 中已配网的设备，并支持将云端房间同步为 Home Assistant 区域。
- **实时状态推送：** 默认通过 MQTT 实时推送状态变化，同时以云端轮询作为兜底保障。
- **丰富的设备支持：** 覆盖灯光、窗帘、开关、插座、风扇、浴霸、传感器、预设模式及 OTA 固件更新。
- **开箱即用的蓝图：** 内置人体感应开灯与设备离线告警自动化蓝图（Blueprint）。
- **安全诊断导出：** 支持导出自动脱敏的 Home Assistant 诊断信息，方便快速排障。

## 支持的平台

| 平台 | 主要能力 |
| --- | --- |
| `light` | 开关、亮度、色温调节 |
| `cover` | 开/关、停止、开合位置控制 |
| `switch` | 开关、插座通断及面板/灯光功能开关 |
| `fan` | 开关、风速与预设模式 |
| `climate` | 浴霸取暖与预设模式控制 |
| `binary_sensor` | 人体感应、门窗、光照、连接状态、低电量 |
| `sensor` | 功率、用电量、电池电量、Wi-Fi 信号 |
| `select` | 风向、浴霸灯、色温预设等选项 |
| `update` | 固件版本检测与 OTA 升级 |

## 安装方式

### 方式一：通过 HACS 安装（推荐）

1. 在 Home Assistant 中打开 **HACS**，进入 **集成（Integrations）**。
2. 点击右上角菜单（`⋮`）→ **自定义存储库（Custom repositories）**。
3. 填入仓库地址 `https://github.com/Exlany/lipro-hass`，类别选择 **集成（Integration）**。
4. 搜索 **Lipro Smart Home** 并下载安装。
5. 重启 Home Assistant。

### 方式二：一键安装脚本

默认自动安装最新稳定版本：

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh)
```

如果系统未安装 `curl`，可使用：

```bash
wget -qO- https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh | bash
```

如需固定安装指定版本，可传入 Release Tag：

```bash
ARCHIVE_TAG=v1.0.4 bash <(curl -fsSL https://raw.githubusercontent.com/Exlany/lipro-hass/main/install.sh)
```

### 方式三：手动安装

1. 从 [GitHub Releases](https://github.com/Exlany/lipro-hass/releases) 下载最新版本的压缩包。
2. 解压后将 `custom_components/lipro` 目录复制到 Home Assistant 的 `config/custom_components/` 目录下。
3. 重启 Home Assistant。

## 配置步骤

点击下方按钮，直接在你的 Home Assistant 实例中发起集成配置：

[![在你的 Home Assistant 中开始配置 Lipro](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=lipro)

或按以下步骤手动添加：

1. 打开 **设置** → **设备与服务** → **添加集成**。
2. 搜索 **Lipro Smart Home**。
3. 输入你的 Lipro 账号手机号与密码。
4. 选择 **全部添加**，同步 Lipro 账号下的设备。选择 **手动选择**，勾选要导入的设备并确认，后续刷新会沿用这次选择。

如需调整手动选择的设备，请在集成的 **配置 → 显示高级设置** 中更新 **设备序列号**。

> **提示：** 后续如修改了 Lipro 账号密码，请直接在集成卡片中使用 **重新配置**，无需删除并重新添加集成。

## 常见使用

### 自动化蓝图（Blueprints）

- **人体感应开灯：**
  [![导入人体感应开灯 Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Exlany/lipro-hass/main/blueprints/automation/lipro/motion_light.yaml)
- **设备离线告警：**
  [![导入设备离线告警 Blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Exlany/lipro-hass/main/blueprints/automation/lipro/device_offline_alert.yaml)

如需手动导入，请将 `blueprints/automation/lipro/` 中的文件复制到 Home Assistant 的 `config/blueprints/automation/lipro/` 目录。

### 常用服务

| 服务名称 | 用途 |
| --- | --- |
| `lipro.refresh_devices` | 在 Lipro App 新增或删除设备后，手动刷新设备列表 |
| `lipro.get_schedules` | 查询设备的按周重复定时任务 |
| `lipro.add_schedule` | 为设备添加按周重复定时任务 |
| `lipro.delete_schedules` | 按任务 ID 删除设备定时任务 |
| `lipro.send_command` | 向设备发送原始云端命令（高级用法） |

## 集成选项

可在 **设置** → **设备与服务** → **Lipro Smart Home** → **配置** 中随时调整：

- **基础选项：** 云端轮询间隔（`10–300 秒`）、MQTT 实时更新、插座功率监测、匿名设备与错误报告分享。
- **高级选项：** 功率查询间隔（`30–300 秒`，默认 `300 秒`）、API 请求超时（`10–60 秒`）、调试模式（诊断与详细日志）、关灯调亮度/色温时自动开灯、强制用云端房间覆盖 HA 区域、命令执行结果校验，以及设备过滤（支持按家庭、型号、Wi-Fi SSID、设备 ID 过滤）。

## 故障排查

完整排查步骤请查阅 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)。

快速自检：

- **设备未显示：** 先确认设备已在 Lipro App 中正常显示，再调用 `lipro.refresh_devices`。
- **登录失败：** 确认手机号与密码在 Lipro App 中可正常登录，然后通过 **重新配置** 更新凭据。
- **状态更新延迟：** 建议保持 MQTT 实时更新开启，必要时适当缩短轮询间隔。

本集成导出的 Home Assistant 诊断信息默认已脱敏，常规排障时可直接安全分享。

## 已知限制

- 依赖 Lipro 云端 API 工作，不支持纯本地控制。
- 设备需先在 Lipro App 中完成配网，才能同步到 Home Assistant。
- 网关设备仅作为桥接使用，不会单独生成 Home Assistant 实体。
- 高频下发控制命令可能触发云端限流。
- 具体可用实体与功能因设备型号而异。

## 支持与文档

- **使用问题与缺陷反馈：** [SUPPORT.md](SUPPORT.md)
- **安全漏洞上报：** [SECURITY.md](SECURITY.md)
- **开发者与架构文档：** [docs/README.md](docs/README.md)

## 免责声明

本项目基于对 Lipro 云端 API 的逆向分析开发，属于社区开源项目，与 Lipro 官方无关联。
