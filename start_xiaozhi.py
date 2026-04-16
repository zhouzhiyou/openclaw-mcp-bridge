#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小龙虾 MCP Bridge - 七牛/小智平台连接器

这个脚本连接到七牛/小智平台的 MCP endpoint，让外部 AI 可以通过 MCP 调用小龙虾

使用方法：
    1. 修改 config.json，填入你的 MCP token
    2. 运行: python start_xiaozhi.py
"""

import asyncio
import json
import logging
import os
import sys
import subprocess

# ---------------- 日志 ----------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('Xiaolongxia-MCP-Bridge-Xiaozhi')

# ---------------- 配置 ----------------
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(CURRENT_DIR, "config.json")
MCP_BRIDGE_SCRIPT = os.path.join(CURRENT_DIR, "mcp_bridge.py")


def load_config() -> dict:
    """加载配置文件"""
    if not os.path.isfile(CONFIG_FILE):
        logger.error(f"配置文件不存在: {CONFIG_FILE}")
        sys.exit(1)
    
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def safe_decode(data: bytes) -> str:
    """安全解码字节流"""
    for encoding in ['utf-8', 'gbk', 'gb2312']:
        try:
            return data.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    return data.decode('utf-8', errors='ignore')


async def pipe_websocket_to_process(websocket, process):
    """WebSocket -> 进程 stdin"""
    try:
        while True:
            message = await websocket.recv()
            if isinstance(message, str):
                message = message.encode('utf-8')
            logger.debug(f"WS -> MCP: {message[:100]}")
            process.stdin.write(message + b'\n')
            process.stdin.flush()
    except Exception as e:
        logger.error(f"WebSocket->进程 管道错误: {e}")
        raise


async def pipe_process_to_websocket(process, websocket):
    """进程 stdout -> WebSocket"""
    try:
        while True:
            data = await asyncio.get_event_loop().run_in_executor(
                None, process.stdout.readline
            )
            if not data:
                logger.info("进程已结束输出")
                break
            text = safe_decode(data)
            logger.debug(f"MCP -> WS: {text[:100]}")
            await websocket.send(text)
    except Exception as e:
        logger.error(f"进程->WebSocket 管道错误: {e}")
        raise


async def pipe_process_stderr_to_terminal(process):
    """进程 stderr -> 终端"""
    try:
        while True:
            data = await asyncio.get_event_loop().run_in_executor(
                None, process.stderr.readline
            )
            if not data:
                break
            text = safe_decode(data)
            sys.stderr.write(text + "\n")
            sys.stderr.flush()
    except Exception as e:
        logger.error(f"进程 stderr 管道错误: {e}")


async def connect_to_xiaozhi(uri: str):
    """连接到小智平台"""
    import websockets
    
    logger.info(f"正在连接到小智平台...")
    
    async with websockets.connect(uri) as websocket:
        logger.info("✅ 成功连接到小智平台！")
        
        # 启动 MCP Bridge 进程
        process = subprocess.Popen(
            [sys.executable, MCP_BRIDGE_SCRIPT],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
            cwd=CURRENT_DIR
        )
        logger.info(f"已启动 MCP Bridge 进程 (PID: {process.pid})")
        
        # 启动数据管道
        await asyncio.gather(
            pipe_websocket_to_process(websocket, process),
            pipe_process_to_websocket(process, websocket),
            pipe_process_stderr_to_terminal(process),
            return_exceptions=True
        )


async def main():
    """主函数"""
    config = load_config()
    mcp_endpoint = config.get("MCP_ENDPOINT", "")
    
    if not mcp_endpoint or "YOUR_TOKEN_HERE" in mcp_endpoint:
        logger.error("="*50)
        logger.error("请先在 config.json 中配置 MCP_ENDPOINT")
        logger.error("获取方式：登录小智平台，创建 MCP 接入点")
        logger.error("="*50)
        sys.exit(1)
    
    logger.info("="*50)
    logger.info("小龙虾 MCP Bridge - 七牛/小智平台连接器")
    logger.info(f"小龙虾 Gateway: {config.get('OPENCLAW_GATEWAY_URL')}")
    logger.info("="*50)
    
    while True:
        try:
            await connect_to_xiaozhi(mcp_endpoint)
        except Exception as e:
            logger.error(f"连接错误: {e}")
        
        logger.info("5秒后重连...")
        await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n用户中断，程序退出")
