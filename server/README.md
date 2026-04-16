# AIGF OpenClaw MCP Server

多智能体统一 MCP 服务 - 让多个智能体通过同一个 MCP 服务控制对应的小龙虾。

## 架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                              云端                                    │
│  ┌──────────────┐      ┌──────────────────────────────────────────┐│
│  │ 七牛/小智平台 │ ───→ │              MCP 服务                    ││
│  └──────────────┘      │  ┌────────────┐  ┌────────────────────┐  ││
│                        │  │ MCP Tools  │  │  WebSocket Server  │  ││
│                        │  └────────────┘  └────────────────────┘  ││
│                        │         ▲                   ▲            ││
│                        └─────────│───────────────────│────────────┘│
│                                  │                   │             │
└──────────────────────────────────│───────────────────│─────────────┘
                                   │             WebSocket
                                   │                   │
┌──────────────────────────────────│───────────────────│─────────────┐
│                              内网│                   │             │
│                        ┌─────────│───────────────────│──────────┐  │
│                        │         ▼                   ▼          │  │
│                        │   ┌──────────────────────────────┐     │  │
│                        │   │      桥接客户端 (Python)      │     │  │
│                        │   │    openclaw-bridge-client    │     │  │
│                        │   └──────────────────────────────┘     │  │
│                        │                 │                       │  │
│                        │                 │ CLI                   │  │
│                        │                 ▼                       │  │
│                        │   ┌──────────────────────────────┐     │  │
│                        │   │          小龙虾              │     │  │
│                        │   └──────────────────────────────┘     │  │
│                        └────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## 组件说明

| 组件 | 位置 | 功能 |
|------|------|------|
| MCP 服务 | 云端 | 接收平台调用，路由命令到对应客户端 |
| 桥接客户端 | 本地 | 连接 MCP 服务，执行本地命令 |
| 小龙虾 | 本地 | AI Agent，执行实际任务 |

## 快速开始

### 1. 部署 MCP 服务

```bash
cd D:/project/aigf-openclaw-mcp
mvn clean package -DskipTests
java -jar target/aigf-openclaw-mcp-1.0.0.jar
```

服务启动后：
- MCP 端点: `http://localhost:8001`
- WebSocket 端点: `ws://localhost:8001/ws/bridge`

### 2. 运行桥接客户端

```bash
cd D:/project/openclaw-bridge-client
pip install -r requirements.txt
python ui.py
```

配置项：
- **服务器地址**: `ws://your-server:8001/ws/bridge`
- **智能体ID**: 在管理后台配置的智能体标识
- **OpenClaw路径**: OpenClaw CLI 程序路径

### 3. 管理智能体映射

在管理后台 (`D:/project/web/shuijingqiu-ui-admin`) 的设备管理页面配置 OpenClaw 会话。

## MCP 工具

### send_command

发送命令给小龙虾。

```json
{
  "name": "send_command",
  "arguments": {
    "command": "读取 C:\\test.txt 文件内容",
    "timeout": 120
  }
}
```

### quick_message

发送快速消息。

```json
{
  "name": "quick_message",
  "arguments": {
    "message": "今天天气怎么样"
  }
}
```

### check_health

健康检查，显示客户端连接状态。

## 智能体标识

七牛/小智平台通过 HTTP Header 传递智能体标识：

| Header | 说明 |
|--------|------|
| `X-Linx-Agent-Id` | 智能体 ID |
| `X-Linx-Device-Id` | 设备 ID |

## WebSocket 消息协议

### 客户端 -> 服务端

**注册**:
```json
{
  "type": "register",
  "clientId": "client-001",
  "agentId": "agent-001"
}
```

**命令响应**:
```json
{
  "type": "response",
  "requestId": "uuid",
  "result": "执行结果"
}
```

**心跳**:
```json
{
  "type": "heartbeat",
  "clientId": "client-001"
}
```

### 服务端 -> 客户端

**命令**:
```json
{
  "type": "command",
  "requestId": "uuid",
  "command": "打开浏览器",
  "timeout": 120
}
```

## 相关项目

- **桥接客户端**: `D:/project/openclaw-bridge-client` (Python + Tkinter)
- **本地管理服务**: `D:/project/shuijingqiu - 副本`
- **管理后台前端**: `D:/project/web/shuijingqiu-ui-admin`

## 故障排查

1. **客户端未连接**: 确认桥接客户端正在运行，检查 WebSocket 连接
2. **命令超时**: 增加超时时间，检查小龙虾 CLI 是否可用
3. **智能体未找到**: 确认 agentId 配置正确
