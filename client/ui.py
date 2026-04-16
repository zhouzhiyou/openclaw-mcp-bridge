#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenClaw MCP 桥接客户端 - GUI界面
支持 Windows 和 macOS
"""

import asyncio
import json
import logging
import os
import platform
import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from typing import Optional

from client import OpenClawBridgeClient

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config() -> dict:
    """加载配置"""
    default_config = {
        "server_url": "ws://127.0.0.1:8001/ws/bridge",
        "agent_id": "",
        "openclaw_path": ""
    }

    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                default_config.update(config)
        except Exception as e:
            logger.error(f"加载配置失败: {e}")

    return default_config


def save_config(config: dict):
    """保存配置"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"保存配置失败: {e}")


class BridgeClientApp:
    """桥接客户端 GUI 应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("OpenClaw MCP 桥接客户端")
        self.root.geometry("600x500")
        self.root.minsize(500, 400)

        # 配置
        self.config = load_config()

        # 客户端
        self.client: Optional[OpenClawBridgeClient] = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.client_thread: Optional[threading.Thread] = None

        # 创建界面
        self.create_widgets()

        # 加载配置到界面
        self.load_config_to_ui()

        # 设置关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="配置", padding="10")
        config_frame.pack(fill=tk.X, pady=(0, 10))

        # 服务器地址
        ttk.Label(config_frame, text="服务器地址:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.server_url_var = tk.StringVar()
        self.server_url_entry = ttk.Entry(config_frame, textvariable=self.server_url_var, width=50)
        self.server_url_entry.grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5)

        # 智能体ID
        ttk.Label(config_frame, text="智能体ID:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.agent_id_var = tk.StringVar()
        self.agent_id_entry = ttk.Entry(config_frame, textvariable=self.agent_id_var, width=50)
        self.agent_id_entry.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)

        # OpenClaw路径
        ttk.Label(config_frame, text="OpenClaw路径:").grid(row=2, column=0, sticky=tk.W, pady=5)
        openclaw_frame = ttk.Frame(config_frame)
        openclaw_frame.grid(row=2, column=1, sticky=tk.EW, padx=5, pady=5)

        self.openclaw_path_var = tk.StringVar()
        self.openclaw_entry = ttk.Entry(openclaw_frame, textvariable=self.openclaw_path_var, width=40)
        self.openclaw_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.browse_btn = ttk.Button(openclaw_frame, text="浏览...", command=self.browse_openclaw)
        self.browse_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # 自动检测按钮
        self.auto_detect_btn = ttk.Button(config_frame, text="自动检测", command=self.auto_detect_openclaw)
        self.auto_detect_btn.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)

        config_frame.columnconfigure(1, weight=1)

        # 状态区域
        status_frame = ttk.LabelFrame(main_frame, text="状态", padding="10")
        status_frame.pack(fill=tk.X, pady=(0, 10))

        # 状态标签
        status_label_frame = ttk.Frame(status_frame)
        status_label_frame.pack(fill=tk.X)

        ttk.Label(status_label_frame, text="连接状态:").pack(side=tk.LEFT)
        self.status_label = ttk.Label(status_label_frame, text="未连接", foreground="red")
        self.status_label.pack(side=tk.LEFT, padx=5)

        ttk.Label(status_label_frame, text="客户端ID:").pack(side=tk.LEFT, padx=(20, 0))
        self.client_id_label = ttk.Label(status_label_frame, text="-")
        self.client_id_label.pack(side=tk.LEFT, padx=5)

        # 控制按钮
        control_frame = ttk.Frame(status_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))

        self.connect_btn = ttk.Button(control_frame, text="连接", command=self.connect)
        self.connect_btn.pack(side=tk.LEFT, padx=5)

        self.disconnect_btn = ttk.Button(control_frame, text="断开", command=self.disconnect, state=tk.DISABLED)
        self.disconnect_btn.pack(side=tk.LEFT, padx=5)

        self.save_config_btn = ttk.Button(control_frame, text="保存配置", command=self.save_current_config)
        self.save_config_btn.pack(side=tk.RIGHT, padx=5)

        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 清空日志按钮
        clear_log_btn = ttk.Button(log_frame, text="清空日志", command=self.clear_log)
        clear_log_btn.pack(anchor=tk.E, pady=(5, 0))

        # 配置日志处理器
        self.setup_log_handler()

    def setup_log_handler(self):
        """配置日志处理器，将日志输出到界面"""
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget

            def emit(self, record):
                msg = self.format(record)
                def append():
                    self.text_widget.configure(state=tk.NORMAL)
                    self.text_widget.insert(tk.END, msg + '\n')
                    self.text_widget.configure(state=tk.DISABLED)
                    self.text_widget.see(tk.END)
                self.text_widget.after(0, append)

        handler = TextHandler(self.log_text)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logging.getLogger().addHandler(handler)

    def load_config_to_ui(self):
        """加载配置到界面"""
        self.server_url_var.set(self.config.get("server_url", ""))
        self.agent_id_var.set(self.config.get("agent_id", ""))
        self.openclaw_path_var.set(self.config.get("openclaw_path", ""))

    def save_current_config(self):
        """保存当前配置"""
        config = {
            "server_url": self.server_url_var.get(),
            "agent_id": self.agent_id_var.get(),
            "openclaw_path": self.openclaw_path_var.get()
        }
        save_config(config)
        self.config = config
        messagebox.showinfo("成功", "配置已保存")

    def browse_openclaw(self):
        """浏览选择 OpenClaw 程序"""
        system = platform.system()
        if system == "Windows":
            filetypes = [("可执行文件", "*.exe *.cmd *.bat"), ("所有文件", "*.*")]
        else:
            filetypes = [("所有文件", "*")]

        from tkinter import filedialog
        filename = filedialog.askopenfilename(
            title="选择 OpenClaw 程序",
            filetypes=filetypes
        )
        if filename:
            self.openclaw_path_var.set(filename)

    def auto_detect_openclaw(self):
        """自动检测 OpenClaw 程序"""
        system = platform.system()
        detected_path = None

        if system == "Windows":
            # Windows: 尝试从环境变量和常见路径检测
            possible_paths = [
                os.path.join(os.environ.get("APPDATA", ""), "npm", "openclaw.cmd"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "npm", "openclaw.cmd"),
                os.path.join(os.environ.get("ProgramFiles", ""), "nodejs", "openclaw.cmd"),
            ]

            # 检查 PATH 环境变量
            path_env = os.environ.get("PATH", "").split(os.pathsep)
            for path_dir in path_env:
                possible_paths.append(os.path.join(path_dir, "openclaw.cmd"))
                possible_paths.append(os.path.join(path_dir, "openclaw.exe"))

        else:  # macOS / Linux
            # macOS: 尝试常见路径
            possible_paths = [
                "/usr/local/bin/openclaw",
                "/usr/bin/openclaw",
                os.path.expanduser("~/.npm-global/bin/openclaw"),
                os.path.expanduser("~/node_modules/.bin/openclaw"),
            ]

            # 检查 PATH 环境变量
            path_env = os.environ.get("PATH", "").split(os.pathsep)
            for path_dir in path_env:
                possible_paths.append(os.path.join(path_dir, "openclaw"))

        # 尝试每个路径
        for path in possible_paths:
            if path and os.path.isfile(path):
                detected_path = path
                break

        if detected_path:
            self.openclaw_path_var.set(detected_path)
            messagebox.showinfo("检测成功", f"已检测到 OpenClaw: {detected_path}")
        else:
            messagebox.showwarning("检测失败", "未能自动检测到 OpenClaw，请手动选择")

    def connect(self):
        """连接到服务器"""
        server_url = self.server_url_var.get().strip()
        agent_id = self.agent_id_var.get().strip()
        openclaw_path = self.openclaw_path_var.get().strip()

        # 验证输入
        if not server_url:
            messagebox.showerror("错误", "请输入服务器地址")
            return
        if not agent_id:
            messagebox.showerror("错误", "请输入智能体ID")
            return
        if not openclaw_path:
            messagebox.showerror("错误", "请选择 OpenClaw 程序路径")
            return
        if not os.path.isfile(openclaw_path):
            messagebox.showerror("错误", "OpenClaw 程序不存在")
            return

        # 更新状态
        self.update_status("正在连接...", "orange")
        self.connect_btn.configure(state=tk.DISABLED)

        # 创建客户端
        self.client = OpenClawBridgeClient(server_url, agent_id, openclaw_path)

        # 更新客户端ID显示
        self.client_id_label.configure(text=self.client.client_id)

        # 在后台线程启动异步事件循环
        self.client_thread = threading.Thread(target=self.run_async_loop, daemon=True)
        self.client_thread.start()

    def run_async_loop(self):
        """运行异步事件循环"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        try:
            self.loop.run_until_complete(self.client.connect())
        except Exception as e:
            logger.error(f"客户端运行异常: {e}")
        finally:
            self.loop.close()

    def disconnect(self):
        """断开连接"""
        if self.client:
            # 在事件循环中执行断开
            if self.loop and self.loop.is_running():
                asyncio.run_coroutine_threadsafe(self.client.disconnect(), self.loop)

        self.update_status("未连接", "red")
        self.client_id_label.configure(text="-")
        self.connect_btn.configure(state=tk.NORMAL)
        self.disconnect_btn.configure(state=tk.DISABLED)

    def update_status(self, status: str, color: str):
        """更新状态显示"""
        def _update():
            self.status_label.configure(text=status, foreground=color)
            if status == "已连接":
                self.connect_btn.configure(state=tk.DISABLED)
                self.disconnect_btn.configure(state=tk.NORMAL)
        self.root.after(0, _update)

    def clear_log(self):
        """清空日志"""
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def on_close(self):
        """关闭窗口"""
        if self.client and self.client.running:
            if messagebox.askokcancel("退出", "客户端正在运行，确定要退出吗？"):
                self.disconnect()
                self.root.destroy()
        else:
            self.root.destroy()

    def run(self):
        """运行应用"""
        self.root.mainloop()


def main():
    """主函数"""
    app = BridgeClientApp()
    app.run()


if __name__ == "__main__":
    main()
