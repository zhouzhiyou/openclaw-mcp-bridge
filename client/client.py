#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenClaw MCP 桥接客户端
连接到云端 MCP 服务，接收命令并在本地执行小龙虾
"""

import asyncio
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from typing import Optional, Callable, List, Dict

import websockets

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SessionInfo:
    """会话信息"""
    def __init__(self, key: str, session_id: str, display_name: str,
                 kind: str, updated_at: int, model: str):
        self.key = key
        self.session_id = session_id
        self.display_name = display_name
        self.kind = kind
        self.updated_at = updated_at
        self.model = model
        self.age_minutes = (int(time.time() * 1000) - updated_at) / 60000

    def __repr__(self):
        return f"SessionInfo({self.display_name}, {self.session_id[:8]}...)"


class OpenClawBridgeClient:
    """OpenClaw 桥接客户端"""

    def __init__(self, server_url: str, mac_address: str, session_id: str,
                 openclaw_path: str = None,
                 on_connected: Optional[Callable[[], None]] = None,
                 on_disconnected: Optional[Callable[[], None]] = None):
        self.server_url = server_url
        self.mac_address = mac_address
        self.session_id = session_id
        self.openclaw_path = openclaw_path or self._find_openclaw()
        self.client_id = str(uuid.uuid4())[:8]
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self.last_heartbeat = None
        self.reconnect_delay = 1
        self.max_reconnect_delay = 60
        self.on_connected = on_connected
        self.on_disconnected = on_disconnected

    def _find_openclaw(self) -> str:
        """自动查找 OpenClaw CLI"""
        # 尝试从 PATH 查找
        openclaw = shutil.which("openclaw")
        if openclaw:
            return openclaw

        # 尝试常见路径
        if platform.system() == "Windows":
            possible_paths = [
                os.path.join(os.environ.get("APPDATA", ""), "npm", "openclaw.cmd"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "npm", "openclaw.cmd"),
            ]
        else:
            possible_paths = [
                "/usr/local/bin/openclaw",
                "/usr/bin/openclaw",
                os.path.expanduser("~/.openclaw/bin/openclaw"),
            ]

        for path in possible_paths:
            if path and os.path.isfile(path):
                return path

        return "openclaw"  # 默认值，依赖 PATH

    def get_sessions(self) -> List[SessionInfo]:
        """获取 OpenClaw 会话列表"""
        sessions = []
        try:
            result = subprocess.run(
                [self.openclaw_path, "sessions", "--json"],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=10
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                for s in data.get("sessions", []):
                    # 解析 key 生成友好的显示名称
                    key = s.get("key", "")
                    session_id = s.get("sessionId", "")
                    kind = s.get("kind", "direct")
                    updated_at = s.get("updatedAt", 0)
                    model = s.get("model", "")

                    # 生成友好的显示名称
                    display_name = self._parse_session_key(key, kind, updated_at)

                    sessions.append(SessionInfo(
                        key=key,
                        session_id=session_id,
                        display_name=display_name,
                        kind=kind,
                        updated_at=updated_at,
                        model=model
                    ))
            else:
                logger.error(f"获取会话列表失败: {result.stderr}")
        except Exception as e:
            logger.error(f"获取会话列表异常: {e}")
        return sessions

    def _parse_session_key(self, key: str, kind: str, updated_at: int) -> str:
        """解析会话 key 生成友好的显示名称"""
        # key 格式: agent:{agentId}:{channel}:{target}
        parts = key.split(":")

        age_minutes = (int(time.time() * 1000) - updated_at) / 60000
        age_str = self._format_age(age_minutes)

        if len(parts) < 3:
            return f"未知会话 ({age_str})"

        agent_id = parts[1] if len(parts) > 1 else "main"
        channel = parts[2] if len(parts) > 2 else ""
        target = ":".join(parts[3:]) if len(parts) > 3 else ""

        # 根据渠道生成名称
        if channel == "main" or channel == agent_id:
            name = "主会话"
        elif channel == "openclaw-weixin":
            if kind == "group":
                # 群聊
                name = f"微信群: {target[:20]}..." if len(target) > 20 else f"微信群: {target}"
            else:
                name = f"微信: {target}"
        elif channel == "openai":
            name = "OpenAI 会话"
        elif channel == "cron":
            name = f"定时任务"
        elif channel == "telegram":
            name = f"Telegram: {target}"
        elif channel == "whatsapp":
            name = f"WhatsApp: {target}"
        elif channel == "discord":
            name = f"Discord: {target}"
        else:
            # 其他渠道，显示渠道名
            name = f"{channel}" if channel else "未知"

        return f"{name} ({age_str})"

    def _format_age(self, age_minutes: float) -> str:
        """格式化时间差"""
        if age_minutes < 1:
            return "刚刚"
        elif age_minutes < 60:
            return f"{int(age_minutes)}分钟前"
        elif age_minutes < 1440:
            return f"{int(age_minutes / 60)}小时前"
        else:
            return f"{int(age_minutes / 1440)}天前"

    @staticmethod
    def get_sessions_static(openclaw_path: str = None) -> List[Dict]:
        """静态方法：获取会话列表（供 UI 调用）"""
        openclaw = openclaw_path or shutil.which("openclaw")
        if not openclaw:
            # 尝试常见路径
            if platform.system() == "Windows":
                possible_paths = [
                    os.path.join(os.environ.get("APPDATA", ""), "npm", "openclaw.cmd"),
                    os.path.join(os.environ.get("LOCALAPPDATA", ""), "npm", "openclaw.cmd"),
                ]
            else:
                possible_paths = [
                    "/usr/local/bin/openclaw",
                    "/usr/bin/openclaw",
                ]
            for path in possible_paths:
                if path and os.path.isfile(path):
                    openclaw = path
                    break

        if not openclaw:
            return []

        try:
            result = subprocess.run(
                [openclaw, "sessions", "--json"],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=10
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                sessions = []
                for s in data.get("sessions", []):
                    key = s.get("key", "")
                    session_id = s.get("sessionId", "")
                    kind = s.get("kind", "direct")
                    updated_at = s.get("updatedAt", 0)

                    age_minutes = (int(time.time() * 1000) - updated_at) / 60000

                    # 生成显示名称
                    parts = key.split(":")
                    channel = parts[2] if len(parts) > 2 else ""
                    target = ":".join(parts[3:]) if len(parts) > 3 else ""

                    if channel == "main" or (len(parts) == 3 and parts[1] == parts[2]):
                        name = "主会话"
                    elif channel == "openclaw-weixin":
                        if kind == "group":
                            name = f"微信群: {target[:15]}..." if len(target) > 15 else f"微信群: {target}"
                        else:
                            name = f"微信: {target[:15]}..." if len(target) > 15 else f"微信: {target}"
                    elif channel == "openai":
                        name = "OpenAI 会话"
                    elif channel == "cron":
                        name = "定时任务"
                    elif channel:
                        name = channel
                    else:
                        name = "未知"

                    # 格式化时间
                    if age_minutes < 1:
                        age_str = "刚刚"
                    elif age_minutes < 60:
                        age_str = f"{int(age_minutes)}分钟前"
                    elif age_minutes < 1440:
                        age_str = f"{int(age_minutes / 60)}小时前"
                    else:
                        age_str = f"{int(age_minutes / 1440)}天前"

                    display_name = f"{name} ({age_str})"

                    sessions.append({
                        "key": key,
                        "session_id": session_id,
                        "display_name": display_name,
                        "kind": kind,
                        "model": s.get("model", "")
                    })
                return sessions
        except Exception as e:
            logger.error(f"获取会话列表异常: {e}")
        return []

    async def connect(self):
        """连接到服务器"""
        try:
            logger.info(f"正在连接到服务器: {self.server_url}")
            self.websocket = await websockets.connect(self.server_url)
            self.running = True
            self.reconnect_delay = 1  # 重置重连延迟

            # 发送注册消息
            await self.register()

            # 启动心跳任务
            asyncio.create_task(self.heartbeat_loop())

            # 接收消息循环
            await self.message_loop()

        except Exception as e:
            logger.error(f"连接失败: {e}")
            await self.reconnect()

    async def register(self):
        """发送注册消息"""
        register_msg = {
            "type": "register",
            "clientId": self.client_id,
            "macAddress": self.mac_address
        }
        await self.websocket.send(json.dumps(register_msg))
        logger.info(f"已发送注册请求: clientId={self.client_id}, macAddress={self.mac_address}")

    async def message_loop(self):
        """消息接收循环"""
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    await self.handle_message(data)
                except json.JSONDecodeError:
                    logger.error(f"无效的JSON消息: {message}")
                except Exception as e:
                    logger.error(f"处理消息异常: {e}")
        except websockets.ConnectionClosed:
            logger.warning("WebSocket 连接已关闭")
            self.running = False
            if self.on_disconnected:
                self.on_disconnected()
            await self.reconnect()
        except Exception as e:
            logger.error(f"消息循环异常: {e}")
            self.running = False
            if self.on_disconnected:
                self.on_disconnected()
            await self.reconnect()

    async def handle_message(self, data: dict):
        """处理收到的消息"""
        msg_type = data.get("type")

        if msg_type == "register_ack":
            if data.get("success"):
                logger.info(f"注册成功: clientId={data.get('clientId')}, macAddress={data.get('macAddress')}")
                if self.on_connected:
                    self.on_connected()
            else:
                logger.error(f"注册失败: {data.get('message')}")

        elif msg_type == "command":
            await self.handle_command(data)

        elif msg_type == "heartbeat_ack":
            self.last_heartbeat = datetime.now()
            logger.debug("收到心跳响应")

        elif msg_type == "error":
            logger.error(f"服务器错误: {data.get('message')}")

        else:
            logger.warning(f"未知消息类型: {msg_type}")

    async def handle_command(self, data: dict):
        """处理命令"""
        request_id = data.get("requestId")
        command = data.get("command")
        timeout = data.get("timeout", 120)

        logger.info(f"收到命令: requestId={request_id}, command={command[:50] if len(command) > 50 else command}...")

        try:
            # 执行命令
            result = await self.execute_command(command, timeout)

            # 发送响应
            response = {
                "type": "response",
                "requestId": request_id,
                "result": result
            }
            await self.websocket.send(json.dumps(response))
            logger.info(f"命令执行完成: requestId={request_id}")

        except Exception as e:
            error_msg = str(e)
            logger.error(f"命令执行失败: {error_msg}")

            # 发送错误响应
            error_response = {
                "type": "error",
                "requestId": request_id,
                "error": error_msg
            }
            await self.websocket.send(json.dumps(error_response))

    def _run_cli_sync(self, message: str, timeout: int) -> dict:
        """同步执行 CLI（在线程中运行）"""
        # 构建命令
        cmd = f'"{self.openclaw_path}" agent -m "{message}" --json --timeout {timeout}'
        if self.session_id:
            cmd += f' --session-id {self.session_id}'

        logger.info(f"执行命令: {cmd[:100]}...")
        start_time = time.time()

        try:
            # 使用 stdin=DEVNULL 避免 stdio 冲突
            result = subprocess.run(
                cmd,
                shell=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=timeout + 30
            )
            logger.info(f"CLI 返回码: {result.returncode}")

            if result.stderr:
                logger.debug(f"stderr: {result.stderr[:500]}")

        except subprocess.TimeoutExpired:
            logger.error("CLI 执行超时")
            return {"success": False, "error": f"执行超时（{timeout + 30}秒）"}
        except Exception as e:
            logger.error(f"CLI 执行异常: {e}")
            return {"success": False, "error": str(e)}

        elapsed = time.time() - start_time
        logger.info(f"CLI 执行耗时: {elapsed:.1f}秒")

        if result.returncode == 0:
            output = result.stdout
            logger.debug(f"输出长度: {len(output)} 字符")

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

                json_str = output[json_start:last_brace + 1]
                try:
                    data = json.loads(json_str)
                    payloads = data.get("payloads", [])
                    if payloads:
                        reply = payloads[0].get("text", "")
                    else:
                        reply = json.dumps(data, ensure_ascii=False)
                    return {"success": True, "reply": reply, "elapsed": elapsed}
                except json.JSONDecodeError:
                    # 如果无法解析 JSON，直接返回原始输出
                    return {"success": True, "reply": output, "elapsed": elapsed}

            return {"success": False, "error": "输出中没有找到 JSON"}
        else:
            error_msg = result.stderr if result.stderr else f"返回码: {result.returncode}"
            return {"success": False, "error": error_msg, "elapsed": elapsed}

    async def execute_command(self, command: str, timeout: int) -> str:
        """执行 OpenClaw 命令"""
        logger.info(f"开始执行命令, timeout={timeout}")

        try:
            # 使用 asyncio.to_thread 在线程中运行同步 subprocess
            result = await asyncio.to_thread(
                self._run_cli_sync,
                command,
                timeout
            )

            if result["success"]:
                logger.info(f"命令执行成功")
                return result["reply"]
            else:
                raise Exception(result["error"])

        except FileNotFoundError:
            raise Exception(f"找不到 OpenClaw CLI: {self.openclaw_path}")

    async def heartbeat_loop(self):
        """心跳循环"""
        while self.running and self.websocket:
            try:
                await asyncio.sleep(30)  # 每30秒发送心跳
                if self.running and self.websocket:
                    heartbeat = {
                        "type": "heartbeat",
                        "clientId": self.client_id
                    }
                    await self.websocket.send(json.dumps(heartbeat))
                    logger.debug("发送心跳")
            except Exception as e:
                logger.error(f"心跳发送失败: {e}")
                break

    async def reconnect(self):
        """重连"""
        if self.reconnect_delay > self.max_reconnect_delay:
            self.reconnect_delay = self.max_reconnect_delay

        logger.info(f"{self.reconnect_delay}秒后尝试重连...")
        await asyncio.sleep(self.reconnect_delay)
        self.reconnect_delay *= 2  # 指数退避

        await self.connect()

    async def disconnect(self):
        """断开连接"""
        self.running = False
        if self.websocket:
            await self.websocket.close()
            logger.info("已断开连接")

    def get_status(self) -> dict:
        """获取客户端状态"""
        return {
            "client_id": self.client_id,
            "mac_address": self.mac_address,
            "session_id": self.session_id,
            "connected": self.websocket is not None and self.websocket.open,
            "running": self.running,
            "last_heartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None
        }
