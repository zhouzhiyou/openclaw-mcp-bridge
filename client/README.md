# OpenClaw MCP 桥接客户端

本地桥接客户端，用于连接云端 MCP 服务，接收命令并在本地执行小龙虾。

## 架构

```
云端 MCP 服务
    ↑ WebSocket (注册时携带 MAC 地址)
本地桥接客户端 (本服务)
    ↓ CLI (openclaw agent -m "命令" --session-id 会话ID)
小龙虾
```

## 功能特性

- 🖥️ **图形界面**: 使用 Tkinter 构建的跨平台 GUI
- 🔄 **实时连接**: WebSocket 长连接，支持自动重连
- 📋 **命令执行**: 接收云端命令并在本地调用小龙虾执行
- 💓 **心跳保活**: 自动发送心跳保持连接
- 💾 **配置保存**: 自动保存配置到本地文件
- 📑 **会话管理**: 自动获取并显示小龙虾会话列表，支持一键选择
- 📱 **扫码绑定**: 通过扫码登录自动获取设备 MAC 地址

## 系统要求

- Python 3.8+
- Windows 10+ 或 macOS 10.14+
- Node.js >= 22.16.0

## 安装

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 OpenClaw CLI

确保已安装 Node.js >= 22.16.0，然后全局安装：

```bash
npm install -g @anthropics/claude-code
```

安装后验证：

```bash
openclaw --version
```

## 使用方法

### 启动 GUI

```bash
python ui.py
```

### 配置说明

1. **服务器地址**: MCP 服务的 WebSocket 地址
   - 格式: `ws://服务器地址:端口/ws/bridge`
   - 示例: `ws://api.example.com:8001/ws/bridge`

2. **设备MAC地址**: 设备的唯一标识符
   - 用于智能体路由到对应的客户端
   - 可手动输入或通过**扫码绑定**自动获取
   - 示例: `fc:01:2c:da:18:d2`

3. **小龙虾会话**: 从下拉列表中选择一个会话
   - 自动获取所有可用会话
   - 显示会话名称和最后活跃时间
   - 支持刷新会话列表

> **注意**: OpenClaw CLI 路径会自动从系统 PATH 中检测，无需手动配置。

### 扫码绑定设备

1. 点击"扫码绑定"按钮
2. 使用手机扫描二维码
3. 在手机页面输入手机号获取验证码
4. 输入验证码登录
5. 从设备列表中选择要绑定的设备
6. 确认后 MAC 地址自动填入配置

### 操作步骤

1. 填写服务器地址
2. 输入设备 MAC 地址或点击"扫码绑定"自动获取
3. 从下拉列表中选择一个小龙虾会话（点击"刷新"可更新列表）
4. 点击"保存配置"保存设置
5. 点击"连接"启动客户端
6. 观察日志确认连接成功

## 打包为可执行文件

使用 PyInstaller 将项目打包成独立的可执行文件，无需安装 Python 环境即可运行。

### 安装打包工具

```bash
pip install pyinstaller
```

### Windows 打包

```bash
pyinstaller --onefile --windowed --name "OpenClawBridgeClient" ui.py
```

打包完成后，可执行文件位于 `dist/OpenClawBridgeClient.exe`

### macOS 打包

```bash
pyinstaller --onefile --windowed --name "OpenClawBridgeClient" ui.py
```

打包完成后，可执行文件位于 `dist/OpenClawBridgeClient`

## 配置文件

配置保存在 `config.json` 文件中：

```json
{
  "server_url": "ws://127.0.0.1:8001/ws/bridge",
  "mac_address": "fc:01:2c:da:18:d2",
  "session_id": "7a624aee-178c-431f-97ba-e473380b1664"
}
```

## 消息协议

### 客户端 -> 服务端

**注册消息**:
```json
{
  "type": "register",
  "clientId": "abc123",
  "macAddress": "fc:01:2c:da:18:d2"
}
```

**命令响应**:
```json
{
  "type": "response",
  "requestId": "request-uuid",
  "result": "执行结果..."
}
```

**错误响应**:
```json
{
  "type": "error",
  "requestId": "request-uuid",
  "error": "错误信息..."
}
```

**心跳**:
```json
{
  "type": "heartbeat",
  "clientId": "abc123"
}
```

### 服务端 -> 客户端

**注册确认**:
```json
{
  "type": "register_ack",
  "success": true,
  "clientId": "abc123",
  "macAddress": "fc:01:2c:da:18:d2"
}
```

**命令消息**:
```json
{
  "type": "command",
  "requestId": "request-uuid",
  "command": "打开浏览器访问 https://example.com",
  "timeout": 120
}
```

**心跳响应**:
```json
{
  "type": "heartbeat_ack"
}
```

## 常见问题

### Q: 无法连接到服务器

1. 检查服务器地址是否正确
2. 确认 MCP 服务已启动
3. 检查防火墙是否阻止连接

### Q: 找不到 OpenClaw 程序

1. 确认已全局安装 `@anthropics/claude-code`
2. 手动浏览选择程序路径
3. Windows 用户检查 `%APPDATA%\npm\` 目录

### Q: 会话列表为空或获取失败

1. 确认 OpenClaw 已正确安装并配置
2. 先在终端中运行 `openclaw sessions` 验证会话列表
3. 检查 OpenClaw 是否有活跃的会话

### Q: 扫码绑定提示"二维码已过期"

1. 二维码有效期 5 分钟，请重新点击"扫码绑定"
2. 确保手机网络正常

### Q: 扫码登录后没有设备可选

1. 确认已在万物连平台绑定设备
2. 检查设备是否在账户下注册

### Q: 命令执行失败

1. 检查 OpenClaw 是否正确配置
2. 确认 Node.js 版本 >= 22.16.0
3. 确认选择的会话有效
4. 查看 OpenClaw 日志获取详细错误

## 开发说明

### 项目结构

```
client/
├── client.py        # 核心客户端逻辑
├── ui.py            # Tkinter GUI
├── requirements.txt # Python 依赖
├── config.json      # 配置文件（运行时生成）
└── README.md        # 说明文档
```

### 核心类

- `OpenClawBridgeClient`: WebSocket 客户端，处理连接、消息和命令执行
- `SessionInfo`: 会话信息数据类
- `QRCodeDialog`: 二维码对话框
- `BridgeClientApp`: Tkinter GUI 应用

## 许可证

MIT License
