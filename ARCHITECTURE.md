# 多智能体统一 MCP 服务架构设计

## 1. 背景与目标

### 当前问题

```
当前架构（1对1）:
智能体A → 七牛MCP → MCP Bridge A (进程1) → 小龙虾A (session-1)
智能体B → 七牛MCP → MCP Bridge B (进程2) → 小龙虾B (session-2)
智能体C → 七牛MCP → MCP Bridge C (进程3) → 小龙虾C (session-3)
```

问题：
- 每个智能体需要独立部署一个 MCP Bridge 进程
- 资源浪费，管理复杂
- 无法统一监控和管理

### 目标架构

```
新架构（多对一）:
智能体A ─┐                    ┌→ 小龙虾A (session-1)
智能体B ─┼→ 七牛MCP → 统一MCP服务 ─┼→ 小龙虾B (session-2)
智能体C ─┘                    └→ 小龙虾C (session-3)
```

优势：
- 单一 MCP 服务入口
- 统一管理所有智能体-小龙虾映射
- 便于监控和维护

## 2. 智能体标识获取方式

### 2.1 七牛/小智平台传递方式

根据 Java 项目 `aigf-server-mcp-new` 的实现，平台通过 **HTTP Header** 传递智能体标识：

| Header | 说明 |
|--------|------|
| `X-Linx-Device-Id` | 设备 MAC 地址 |
| `X-Linx-Agent-Id` | 智能体 ID |

### 2.2 获取流程

```
1. 平台发起 MCP 调用，携带 HTTP Header
2. MCP 服务拦截请求，提取 Header
3. 根据 X-Linx-Agent-Id 查找对应的 SessionId
4. 使用对应 SessionId 调用小龙虾
```

## 3. 系统架构

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                     七牛/小智 MCP Proxy                          │
│              (wss://xrobo.qiniu.com/v1/mcpproxy)               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ WebSocket + HTTP Headers
                              │ (X-Linx-Agent-Id: agent_001)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    统一 MCP Bridge 服务                          │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  HTTP Header 拦截器                                       │ │
│  │  - 提取 X-Linx-Agent-Id                                   │ │
│  │  - 存入请求上下文                                         │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  会话管理器 (SessionManager)                               │ │
│  │  - AgentId ↔ SessionId 映射表                            │ │
│  │  - 支持 HTTP API 动态注册/更新                            │ │
│  │  - 支持持久化存储                                         │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  MCP 工具处理器                                           │ │
│  │  - send_command: 根据 AgentId 路由到对应小龙虾            │ │
│  │  - quick_message: 快速消息                                │ │
│  │  - check_health: 健康检查                                 │ │
│  │  - register_session: 注册新会话                           │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   ┌──────────┐         ┌──────────┐         ┌──────────┐
   │ 小龙虾A  │         │ 小龙虾B  │         │ 小龙虾C  │
   │ session-1│         │ session-2│         │ session-3│
   └──────────┘         └──────────┘         └──────────┘
```

### 3.2 组件说明

| 组件 | 说明 |
|------|------|
| HTTP Header 拦截器 | 从 MCP 请求中提取智能体标识 |
| SessionManager | 维护 AgentId 到 SessionId 的映射 |
| MCP 工具处理器 | 根据 AgentId 路由到对应的小龙虾 |

## 4. 数据模型

### 4.1 会话映射表

```json
{
  "sessions": {
    "agent_001": {
      "session_id": "7a624aee-178c-431f-97ba-e473380b1664",
      "device_id": "00:1A:2B:3C:4D:5E",
      "created_at": "2026-04-16T10:00:00Z",
      "last_active": "2026-04-16T18:30:00Z"
    },
    "agent_002": {
      "session_id": "8b735ff1-289d-442f-a8cb-f584491c2775",
      "device_id": "00:1A:2B:3C:4D:6F",
      "created_at": "2026-04-16T11:00:00Z",
      "last_active": "2026-04-16T19:00:00Z"
    }
  }
}
```

### 4.2 存储方式

- **开发环境**: JSON 文件 (`sessions.json`)
- **生产环境**: Redis / MySQL

## 5. API 设计

### 5.1 MCP 工具

#### send_command
发送命令给对应小龙虾。

```json
{
  "name": "send_command",
  "arguments": {
    "command": "读取 C:\\test.txt 文件内容",
    "timeout": 120
  }
}
```

**路由逻辑**：
1. 从 HTTP Header 获取 `X-Linx-Agent-Id`
2. 从 SessionManager 查询对应的 `session_id`
3. 使用该 `session_id` 调用 OpenClaw CLI

#### register_session (新增)
注册智能体-会话映射。

```json
{
  "name": "register_session",
  "arguments": {
    "agent_id": "agent_001",
    "session_id": "7a624aee-178c-431f-97ba-e473380b1664",
    "device_id": "00:1A:2B:3C:4D:5E"
  }
}
```

#### list_sessions (新增)
列出所有注册的会话。

```json
{
  "name": "list_sessions",
  "arguments": {}
}
```

### 5.2 HTTP API (管理接口)

#### POST /api/sessions
注册新会话映射。

```bash
curl -X POST http://localhost:8080/api/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "agent_001",
    "session_id": "7a624aee-178c-431f-97ba-e473380b1664",
    "device_id": "00:1A:2B:3C:4D:5E"
  }'
```

#### GET /api/sessions
获取所有会话映射。

#### DELETE /api/sessions/{agent_id}
删除会话映射。

## 6. 代码修改清单

### 6.1 新增文件

| 文件 | 说明 |
|------|------|
| `session_manager.py` | 会话管理器，维护 AgentId↔SessionId 映射 |
| `context.py` | 请求上下文，存储当前请求的 AgentId |
| `api_server.py` | HTTP API 服务器（可选，用于管理接口）|

### 6.2 修改文件

| 文件 | 修改内容 |
|------|----------|
| `mcp_bridge.py` | 添加 Header 解析，集成 SessionManager |
| `start_xiaozhi.py` | 添加 Header 透传逻辑 |
| `config.json` | 添加默认 Session 配置方式 |

### 6.3 修改详情

#### mcp_bridge.py 修改

```python
# 新增：请求上下文
class RequestContext:
    _current: dict = {}

    @classmethod
    def set_agent_id(cls, agent_id: str):
        cls._current['agent_id'] = agent_id

    @classmethod
    def get_agent_id(cls) -> str:
        return cls._current.get('agent_id')

# 新增：SessionManager
class SessionManager:
    def __init__(self):
        self.sessions = {}  # agent_id -> session_id

    def get_session_id(self, agent_id: str) -> str:
        return self.sessions.get(agent_id)

    def register(self, agent_id: str, session_id: str):
        self.sessions[agent_id] = session_id

# 修改：call_openclaw_agent
async def call_openclaw_agent(message: str, timeout: float = 60.0) -> dict:
    # 获取当前 AgentId
    agent_id = RequestContext.get_agent_id()

    # 查找对应的 SessionId
    if agent_id:
        session_id = session_manager.get_session_id(agent_id)
    else:
        session_id = DEFAULT_SESSION_ID  # 兼容模式

    # 调用 OpenClaw CLI
    ...
```

#### start_xiaozhi.py 修改

```python
async def pipe_websocket_to_process(websocket, process):
    while True:
        message = await websocket.recv()
        
        # 新增：提取 Header 并传递给 MCP Bridge
        # WebSocket 消息格式可能需要根据平台实际情况调整
        if isinstance(message, str):
            data = json.loads(message)
            headers = data.get('_headers', {})
            agent_id = headers.get('X-Linx-Agent-Id')
            if agent_id:
                # 设置上下文
                pass

        process.stdin.write(message.encode('utf-8') + b'\n')
        process.stdin.flush()
```

## 7. 兼容性考虑

### 7.1 向后兼容

如果请求中没有 `X-Linx-Agent-Id` Header，使用默认 SessionId（当前行为）。

```python
session_id = session_manager.get_session_id(agent_id) or DEFAULT_SESSION_ID
```

### 7.2 七牛平台适配

需要确认七牛 MCP Proxy 是否会透传 HTTP Header。如果不支持，备选方案：

1. **方案A**: 在 MCP 工具参数中显式传递 `agent_id`
2. **方案B**: 使用不同的 MCP endpoint（每个智能体一个 endpoint）

## 8. 部署架构

### 8.1 单机部署

```
┌─────────────────────────────────────┐
│            单机服务器                │
│  ┌───────────────────────────────┐  │
│  │  统一 MCP Bridge              │  │
│  │  - MCP Server (stdio)         │  │
│  │  - Session Manager            │  │
│  │  - HTTP API (可选)            │  │
│  └───────────────────────────────┘  │
│                │                     │
│  ┌─────────────┴───────────────┐    │
│  │  sessions.json              │    │
│  └─────────────────────────────┘    │
└─────────────────────────────────────┘
```

### 8.2 分布式部署

```
┌──────────────────────────────────────────────────────────┐
│                     负载均衡器                            │
└──────────────────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐  ┌───────────────┐  ┌───────────────┐
│ MCP Bridge 1  │  │ MCP Bridge 2  │  │ MCP Bridge 3  │
└───────────────┘  └───────────────┘  └───────────────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│                     Redis (Session Store)                 │
└──────────────────────────────────────────────────────────┘
```

## 9. 实现计划

### Phase 1: 核心功能
1. 实现 SessionManager
2. 修改 mcp_bridge.py 支持路由
3. 适配七牛平台 Header 传递

### Phase 2: 管理接口
1. 添加 HTTP API
2. 实现会话注册/删除
3. 添加健康检查

### Phase 3: 生产优化
1. Redis 存储
2. 分布式部署支持
3. 监控和日志

## 10. 风险与问题

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 七牛平台不支持 Header 透传 | 无法获取 AgentId | 使用参数传递或多个 endpoint |
| Session 映射丢失 | 路由失败 | 持久化存储 + 自动恢复 |
| 单点故障 | 服务不可用 | 集群部署 + 健康检查 |
