#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小龙虾 MCP Bridge - 使用 OpenClaw CLI

让外部系统通过 MCP 协议给小龙虾下达命令
"""

import asyncio
import json
import logging
import os
import sys
import shutil
import subprocess
import time
from typing import Optional, Dict, Any

# ---------------- 配置 ----------------
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(CURRENT_DIR, "config.json")

def load_config() -> dict:
    if os.path.isfile(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

CONFIG = load_config()
SESSION_ID = CONFIG.get("OPENCLAW_SESSION_ID", "")
DEFAULT_TIMEOUT = CONFIG.get("DEFAULT_TIMEOUT", 120)

# 查找 openclaw CLI（跨平台）
def find_openclaw_cli() -> str:
    """查找 OpenClaw CLI 路径，支持 Windows 和 macOS/Linux"""
    # 1. 先在 PATH 中查找
    cli = shutil.which("openclaw")
    if cli:
        return cli

    # 2. 检查常见安装路径
    home = os.path.expanduser("~")
    possible_paths = [
        os.path.join(home, ".openclaw", "bin", "openclaw"),
        os.path.join(home, ".openclaw", "bin", "openclaw.exe"),  # Windows
        os.path.join(home, ".local", "bin", "openclaw"),  # Linux/macOS
        "/usr/local/bin/openclaw",  # macOS
    ]

    for path in possible_paths:
        if os.path.isfile(path):
            return path

    # 3. 默认返回第一个可能的路径（会在后面报错）
    return os.path.join(home, ".openclaw", "bin", "openclaw")

OPENCLAW_BIN = find_openclaw_cli()

# ---------------- 日志 ----------------
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True
)
logger = logging.getLogger('Xiaolongxia-MCP-Bridge')
logger.setLevel(logging.DEBUG)

# ---------------- MCP Server ----------------
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# 创建 MCP Server
server = Server("xiaolongxia-bridge")

# ---------------- OpenClaw CLI 客户端 ----------------

def _run_cli_sync(message: str, timeout: int, session_id: str) -> dict:
    """同步执行 CLI（在线程中运行）"""
    # Windows 上 .CMD/.BAT 文件需要 shell=True
    use_shell = sys.platform == "win32" and (
        OPENCLAW_BIN.lower().endswith(".cmd") or
        OPENCLAW_BIN.lower().endswith(".bat")
    )

    logger.info(f"[THREAD] 开始执行 CLI 命令...")
    logger.info(f"[THREAD] CLI: {OPENCLAW_BIN}")
    logger.info(f"[THREAD] use_shell: {use_shell}")

    start_time = time.time()
    logger.info("[THREAD] 调用 subprocess.run...")

    try:
        if use_shell:
            # Windows 脚本文件需要 shell=True，使用字符串命令
            # 使用 subprocess.list2cmdline 正确转义参数
            cmd_str = subprocess.list2cmdline([
                OPENCLAW_BIN,
                "agent",
                "-m", message,
                "--json",
                "--timeout", str(timeout),
                "--session-id", session_id
            ])
            result = subprocess.run(
                cmd_str,
                shell=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=timeout + 30
            )
        else:
            # Unix/macOS 或直接可执行文件，使用列表形式
            cmd = [
                OPENCLAW_BIN,
                "agent",
                "-m", message,
                "--json",
                "--timeout", str(timeout),
                "--session-id", session_id
            ]
            result = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=timeout + 30
            )
        logger.info(f"[THREAD] subprocess.run 返回，returncode={result.returncode}")
        if result.stderr:
            logger.info(f"[THREAD] stderr: {result.stderr[:500]}")
    except subprocess.TimeoutExpired as e:
        logger.error(f"[THREAD] subprocess 超时!")
        return {"success": False, "error": f"subprocess 超时（{timeout+30}秒）"}
    except Exception as e:
        logger.error(f"[THREAD] subprocess 异常: {e}")
        return {"success": False, "error": str(e)}

    elapsed = time.time() - start_time
    logger.info(f"[THREAD] CLI 执行耗时: {elapsed:.1f}秒")

    if result.returncode == 0:
        output = result.stdout
        logger.info(f"[THREAD] 输出长度: {len(output)} 字符")
        logger.info(f"[THREAD] 输出前200字符: {output[:200]}")

        # 从末尾找到完整的 JSON 对象
        last_brace = output.rfind('}')
        if last_brace >= 0:
            brace_count = 0
            json_start = 0
            for i in range(last_brace, -1, -1):
                if output[i] == '}':
                    brace_count += 1
                elif output[i] == '{':
                    brace_count -= 1
                    if brace_count == 0:
                        json_start = i
                        break

            json_str = output[json_start:last_brace+1]
            try:
                data = json.loads(json_str)
                payloads = data.get("payloads", [])
                if payloads:
                    reply = payloads[0].get("text", "")
                else:
                    reply = json.dumps(data, ensure_ascii=False)
                return {"success": True, "reply": reply, "elapsed": elapsed}
            except json.JSONDecodeError:
                return {"success": True, "reply": output, "elapsed": elapsed}

        return {"success": False, "error": "输出中没有找到 JSON"}
    else:
        return {"success": False, "error": f"命令失败，返回码: {result.returncode}", "elapsed": elapsed}


async def call_openclaw_agent(message: str, timeout: float = 60.0) -> dict:
    """
    通过 OpenClaw CLI 调用 Agent
    """
    logger.info(f"[ASYNC] call_openclaw_agent 开始")
    logger.info(f"[ASYNC] message: {message[:100]}...")
    logger.info(f"[ASYNC] timeout: {timeout}")

    try:
        session_id = SESSION_ID or "7a624aee-178c-431f-97ba-e473380b1664"
        logger.info(f"[ASYNC] session_id: {session_id}")
        logger.info(f"[ASYNC] 准备调用 asyncio.to_thread...")

        start_time = time.time()

        # 使用 asyncio.to_thread 在线程中运行同步 subprocess
        logger.info("[ASYNC] 进入 asyncio.to_thread...")
        result = await asyncio.to_thread(
            _run_cli_sync,
            message,
            int(timeout),
            session_id
        )
        logger.info("[ASYNC] asyncio.to_thread 返回!")

        elapsed = time.time() - start_time
        logger.info(f"[ASYNC] 总耗时: {elapsed:.1f}秒")
        return result

    except subprocess.TimeoutExpired:
        logger.error("[ASYNC] subprocess.TimeoutExpired")
        return {"success": False, "error": f"请求超时（{timeout}秒）"}
    except FileNotFoundError:
        logger.error("[ASYNC] FileNotFoundError")
        return {"success": False, "error": f"找不到 openclaw CLI: {OPENCLAW_BIN}"}
    except Exception as e:
        logger.error(f"[ASYNC] 异常: {type(e).__name__}: {e}")
        return {"success": False, "error": str(e)}


async def check_gateway_health() -> dict:
    """检查 Gateway 健康状态"""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get("http://127.0.0.1:18789/health")

            if response.status_code == 200:
                return {"success": True, "status": "小龙虾 Gateway 运行正常"}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# ---------------- MCP 工具定义 ----------------

@server.list_tools()
async def list_tools():
    logger.info(">>> list_tools 被调用，返回工具列表")
    tools = [
        Tool(
            name="send_command",
            description="""向小龙虾发送任务指令并等待执行结果。

小龙虾是一个运行在用户本地的 AI Agent，具备以下能力：
- 读写文件、执行代码、操作浏览器
- 搜索网页、访问飞书文档
- 控制电脑上的应用程序
- 回答问题和提供建议

【使用场景】
当你需要帮用户完成实际操作时使用此工具，例如：
- "帮我在 D:\\projects 目录创建一个 README.md 文件"
- "打开浏览器搜索今天的新闻"
- "读取 C:\\config.yaml 的内容并分析"

【返回结果】
返回小龙虾的执行结果或回复，可能是：
- 任务完成确认
- 文件内容或操作结果
- 问题解答或建议
- 错误信息（如任务无法完成）

【注意事项】
- 用自然语言描述任务即可，小龙虾会理解并执行
- 复杂任务可能需要较长时间，可适当增加 timeout
- 执行结果应直接传达给用户，无需过度转述""",
            inputSchema={
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "要执行的命令或任务描述，用自然语言表达"},
                    "timeout": {"type": "integer", "description": "超时时间(秒)，复杂任务建议设置 120 秒以上", "default": 60}
                },
                "required": ["command"]
            }
        ),
        Tool(
            name="quick_message",
            description="""向小龙虾发送简短消息进行对话。

适用于快速问答或简单交互，小龙虾会以对话方式回复。

【使用场景】
- 快速询问问题
- 简单的日常对话
- 确认或提醒事项

【返回结果】
返回小龙虾的文本回复，通常是对话形式的内容。

【注意事项】
- 此工具超时时间固定，复杂任务请使用 send_command
- 回复内容直接展示给用户即可""",
            inputSchema={
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "消息内容，可以是问题或对话内容"}
                },
                "required": ["message"]
            }
        ),
        Tool(
            name="check_health",
            description="检查小龙虾 Gateway 是否正常运行。返回连接状态，用于诊断连接问题。",
            inputSchema={"type": "object", "properties": {}}
        )
    ]
    logger.info(f">>> 返回 {len(tools)} 个工具: {[t.name for t in tools]}")
    return tools

@server.call_tool()
async def call_tool(name: str, arguments: dict):
    logger.info("="*60)
    logger.info(f"[CALL_TOOL] 开始处理: {name}")
    logger.info(f"[CALL_TOOL] 参数: {arguments}")
    logger.info("="*60)

    if name == "check_health":
        logger.info("[CALL_TOOL] 执行 check_health...")
        result = await check_gateway_health()
        if result["success"]:
            return [TextContent(type="text", text=f"✅ {result['status']}")]
        else:
            return [TextContent(type="text", text=f"❌ 无法连接到小龙虾 Gateway: {result.get('error')}")]

    if name == "send_command":
        command = arguments.get("command", "")
        timeout = arguments.get("timeout", DEFAULT_TIMEOUT)
        logger.info(f"[CALL_TOOL] send_command: command={command[:50]}..., timeout={timeout}")
        start_time = time.time()
        logger.info("[CALL_TOOL] 调用 call_openclaw_agent...")
        result = await call_openclaw_agent(command, timeout=timeout)
        total_time = time.time() - start_time
        logger.info(f"[CALL_TOOL] call_openclaw_agent 返回，总耗时: {total_time:.1f}秒")
        if result["success"]:
            logger.info(f"[CALL_TOOL] 成功，reply 长度: {len(result['reply'])}")
            return [TextContent(type="text", text=result["reply"])]
        else:
            logger.error(f"[CALL_TOOL] 失败: {result['error']}")
            return [TextContent(type="text", text=f"错误: {result['error']}")]

    if name == "quick_message":
        message = arguments.get("message", "")
        logger.info(f"[CALL_TOOL] quick_message: message={message[:50]}...")
        start_time = time.time()
        logger.info("[CALL_TOOL] 调用 call_openclaw_agent...")
        result = await call_openclaw_agent(message, timeout=DEFAULT_TIMEOUT)
        total_time = time.time() - start_time
        logger.info(f"[CALL_TOOL] call_openclaw_agent 返回，总耗时: {total_time:.1f}秒")
        if result["success"]:
            logger.info(f"[CALL_TOOL] 成功，reply 长度: {len(result['reply'])}")
            return [TextContent(type="text", text=result["reply"])]
        else:
            logger.error(f"[CALL_TOOL] 失败: {result['error']}")
            return [TextContent(type="text", text=f"错误: {result['error']}")]

    logger.warning(f"[CALL_TOOL] 未知工具: {name}")
    return [TextContent(type="text", text=f"未知工具: {name}")]

# ---------------- 主入口 ----------------

async def main():
    logger.info("="*50)
    logger.info("小龙虾 MCP Bridge 启动中...")
    logger.info(f"OpenClaw CLI: {OPENCLAW_BIN}")
    logger.info(f"Session: {SESSION_ID or '使用默认'}")
    logger.info("="*50)

    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
