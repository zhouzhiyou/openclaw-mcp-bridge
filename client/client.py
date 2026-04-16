#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenClaw MCP 桥接客户端
连接到云端 MCP 服务，接收命令并在本地执行
"""

import asyncio
import json
import logging
import os
import platform
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from typing import Optional

import websockets

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OpenClawBridgeClient:
    """OpenClaw 桥接客户端"""

    def __init__(self, server_url: str, agent_id: str, openclaw_path: str):
        self.server_url = server_url
        self.agent_id = agent_id
        self.openclaw_path = openclaw_path
        self.client_id = str(uuid.uuid4())[:8]
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self.last_heartbeat = None
        self.reconnect_delay = 1
        self.max_reconnect_delay = 60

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
            "agentId": self.agent_id
        }
        await self.websocket.send(json.dumps(register_msg))
        logger.info(f"已发送注册请求: clientId={self.client_id}, agentId={self.agent_id}")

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
            await self.reconnect()
        except Exception as e:
            logger.error(f"消息循环异常: {e}")
            self.running = False
            await self.reconnect()

    async def handle_message(self, data: dict):
        """处理收到的消息"""
        msg_type = data.get("type")

        if msg_type == "register_ack":
            if data.get("success"):
                logger.info(f"注册成功: clientId={data.get('clientId')}")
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

        logger.info(f"收到命令: requestId={request_id}, command={command[:50]}...")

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

    async def execute_command(self, command: str, timeout: int) -> str:
        """执行 OpenClaw 命令"""
        # 构建命令行
        if platform.system() == "Windows":
            # Windows 使用 cmd
            cmd = [self.openclaw_path, "agent", "run", "--command", command]
        else:
            # macOS/Linux
            cmd = [self.openclaw_path, "agent", "run", "--command", command]

        logger.debug(f"执行命令: {' '.join(cmd)}")

        try:
            # 异步执行命令
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout + 10  # 额外10秒缓冲
                )

                if process.returncode == 0:
                    return stdout.decode('utf-8', errors='replace')
                else:
                    error_output = stderr.decode('utf-8', errors='replace')
                    raise Exception(f"命令执行失败 (exit code {process.returncode}): {error_output}")

            except asyncio.TimeoutError:
                process.kill()
                raise Exception("命令执行超时")

        except FileNotFoundError:
            raise Exception(f"找不到 OpenClaw 程序: {self.openclaw_path}")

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
            "agent_id": self.agent_id,
            "connected": self.websocket is not None and self.websocket.open,
            "running": self.running,
            "last_heartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None
        }
