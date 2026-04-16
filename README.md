# 小龙虾 MCP Bridge

让外部系统（如七牛、小智平台）通过 MCP 协议给小龙虾下达命令。

## 架构

```
外部系统（七牛/小智/AI）
    ↓ MCP 调用
start_xiaozhi.py（连接器）
    ↓ stdio
mcp_bridge.py（MCP Server）
    ↓ OpenClaw CLI
小龙虾 Agent
    ↓ 执行命令
返回结果
```

## 文件说明

| 文件 | 作用 |
|------|------|
| `mcp_bridge.py` | MCP Server，定义了给小龙虾发命令的工具 |
| `start_xiaozhi.py` | 连接七牛/小智平台的启动器 |
| `config.json` | 配置文件 |

## 系统要求

- Python 3.8+
- Node.js >= 22.16.0（OpenClaw CLI 依赖）
- 支持 Windows / macOS / Linux

## 快速开始

### 1. 安装依赖

```bash
pip install mcp websockets httpx
```

### 2. 配置

编辑 `config.json`：

```json
{
    "OPENCLAW_GATEWAY_URL": "http://127.0.0.1:18789",
    "OPENCLAW_GATEWAY_TOKEN": "your-gateway-token",
    "OPENCLAW_SESSION_ID": "your-session-id",
    "MCP_ENDPOINT": "wss://api.xiaozhi.me/mcp/?token=YOUR_XIAOZHI_TOKEN",
    "DEFAULT_TIMEOUT": 120
}
```

获取配置信息：

- **Gateway URL**: 运行 `openclaw status` 查看
- **Gateway Token**: 在 `~/.openclaw/openclaw.json` 的 `gateway.auth.token`
- **Session ID**: 在 OpenClaw 中创建或获取
- **MCP_ENDPOINT**: 登录七牛/小智平台创建 MCP 接入点获取

### 3. 运行

```bash
cd openclaw-mcp-bridge
python start_xiaozhi.py
```

## 支持的 MCP 工具

### send_command

向小龙虾发送任务指令并等待执行结果。

```json
{
    "name": "send_command",
    "arguments": {
        "command": "读取 C:\\test.txt 文件内容",
        "timeout": 120
    }
}
```

**适用场景**：执行具体任务（读写文件、操作浏览器、执行代码等）

### quick_message

向小龙虾发送简短消息进行对话。

```json
{
    "name": "quick_message",
    "arguments": {
        "message": "提醒我下午开会"
    }
}
```

**适用场景**：快速问答、简单对话、确认事项

### check_health

检查小龙虾 Gateway 是否正常运行。

```json
{
    "name": "check_health",
    "arguments": {}
}
```

**适用场景**：诊断连接问题

## 小龙虾能力

小龙虾是一个运行在用户本地的 AI Agent，具备以下能力：

- 读写文件、执行代码、操作浏览器
- 搜索网页、访问飞书文档
- 控制电脑上的应用程序
- 回答问题和提供建议

## 测试

不连接外部平台，直接测试 MCP Bridge：

```bash
python mcp_bridge.py
```

然后通过标准输入发送 MCP 请求（JSON-RPC 格式）。

## 日志

程序运行时会输出详细日志，包括：
- MCP 工具调用记录
- OpenClaw CLI 执行状态
- 错误和异常信息

## 故障排查

1. **连接失败**: 检查 `config.json` 中的 `MCP_ENDPOINT` 是否正确
2. **命令超时**: 增加 `timeout` 参数或 `DEFAULT_TIMEOUT` 配置
3. **找不到 OpenClaw CLI**:
   - Windows: 确保 `openclaw` 在 PATH 中，或检查 `~/.openclaw/bin/openclaw.exe`
   - macOS/Linux: 检查 `~/.openclaw/bin/openclaw` 或 `/usr/local/bin/openclaw`
4. **Node.js 版本过低**:
   - OpenClaw 要求 Node.js >= 22.16.0
   - 升级方法：
     ```bash
     # 使用 nvm-windows 升级
     nvm install 22.16.0
     nvm use 22.16.0
     
     # 或直接从官网下载安装
     # https://nodejs.org/en/download/
     ```
5. **编码问题**: 程序已自动处理 UTF-8/GBK/GB2312 编码

## 跨平台兼容性

本项目已针对跨平台兼容进行优化：
- 自动检测 OpenClaw CLI 安装路径
- 支持不同操作系统的编码格式
- 使用标准 Python 库，无平台特定依赖
