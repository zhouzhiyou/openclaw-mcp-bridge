# OpenClaw MCP 桥接客户端

本地桥接客户端，用于连接云端 MCP 服务，接收命令并在本地执行 OpenClaw。

## 架构

```
云端 MCP 服务
    ↑ WebSocket
本地桥接客户端 (本服务)
    ↓ CLI
小龙虾
```

## 功能特性

- 🖥️ **图形界面**: 使用 Tkinter 构建的跨平台 GUI
- 🔄 **实时连接**: WebSocket 长连接，支持自动重连
- 📋 **命令执行**: 接收云端命令并在本地执行
- 💓 **心跳保活**: 自动发送心跳保持连接
- 💾 **配置保存**: 自动保存配置到本地文件

## 系统要求

- Python 3.8+
- Windows 10+ 或 macOS 10.14+
- Node.js >= 22.16.0

## 安装

### 1. 安装 Python 依赖

```bash
cd openclaw-bridge-client
pip install -r requirements.txt
```

### 2. 安装 OpenClaw CLI

确保已安装 Node.js >= 22.16.0，然后全局安装 OpenClaw：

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

2. **智能体ID**: 在管理后台配置的智能体标识
   - 可在设备管理页面查看

3. **OpenClaw路径**: OpenClaw CLI 程序路径
   - Windows: 通常在 `%APPDATA%\npm\openclaw.cmd`
   - macOS: 通常在 `/usr/local/bin/openclaw`
   - 可点击"自动检测"按钮自动查找

### 操作步骤

1. 填写配置信息
2. 点击"保存配置"保存设置
3. 点击"连接"启动客户端
4. 观察日志确认连接成功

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

### 打包参数说明

| 参数 | 说明 |
|------|------|
| `--onefile` | 打包成单个可执行文件 |
| `--windowed` | 不显示命令行窗口（仅 GUI） |
| `--name` | 指定输出文件名 |
| `--icon=xxx.ico` | 指定图标文件（可选） |

### 完整打包命令（带图标）

```bash
# Windows
pyinstaller --onefile --windowed --icon=icon.ico --name "OpenClawBridgeClient" ui.py

# macOS
pyinstaller --onefile --windowed --icon=icon.icns --name "OpenClawBridgeClient" ui.py
```

## 配置文件

配置保存在 `config.json` 文件中：

```json
{
  "server_url": "ws://127.0.0.1:8001/ws/bridge",
  "agent_id": "your-agent-id",
  "openclaw_path": "/usr/local/bin/openclaw"
}
```

## 消息协议

### 客户端 -> 服务端

**注册消息**:
```json
{
  "type": "register",
  "clientId": "abc123",
  "agentId": "agent-001"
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
  "clientId": "abc123"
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

### Q: 命令执行失败

1. 检查 OpenClaw 是否正确配置
2. 确认 Node.js 版本 >= 22.16.0
3. 查看 OpenClaw 日志获取详细错误

## 开发说明

### 项目结构

```
openclaw-bridge-client/
├── client.py        # 核心客户端逻辑
├── ui.py            # Tkinter GUI
├── requirements.txt # Python 依赖
├── config.json      # 配置文件（运行时生成）
└── README.md        # 说明文档
```

### 核心类

- `OpenClawBridgeClient`: WebSocket 客户端，处理连接和消息
- `BridgeClientApp`: Tkinter GUI 应用

## 许可证

MIT License
