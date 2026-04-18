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
import threading
import time
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from typing import Optional, List, Dict
from urllib.parse import urlparse

import requests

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
        "server_url": "ws://127.0.0.1:8000/ws/bridge",
        "mac_address": "",
        "session_id": ""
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


class QRCodeDialog(tk.Toplevel):
    """二维码对话框"""

    def __init__(self, parent, qr_url: str, on_close_callback=None):
        super().__init__(parent)
        self.title("扫码绑定设备")
        self.geometry("360x500")
        self.resizable(False, False)
        self.qr_url = qr_url
        self.on_close_callback = on_close_callback

        # 模态对话框
        self.transient(parent)
        self.grab_set()

        # 创建二维码
        self.create_qr_code(qr_url)

        # 关闭事件
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_qr_code(self, url: str):
        """生成并显示二维码"""
        try:
            import qrcode
            from PIL import ImageTk, Image

            # 生成二维码
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=2,
            )
            qr.add_data(url)
            qr.make(fit=True)

            img = qr.make_image(fill_color="black", back_color="white")
            img = img.resize((220, 220), Image.Resampling.LANCZOS)

            # 显示
            self.photo = ImageTk.PhotoImage(img)

            # 标题
            title_label = ttk.Label(self, text="请使用手机扫描二维码", font=('', 12, 'bold'))
            title_label.pack(pady=(15, 10))

            # 二维码图片
            qr_label = ttk.Label(self, image=self.photo)
            qr_label.pack(pady=5)

            # 提示
            hint_label = ttk.Label(self, text="扫描后登录并选择设备", foreground="gray")
            hint_label.pack(pady=5)

            # 链接区域
            link_frame = ttk.Frame(self)
            link_frame.pack(pady=10, padx=15, fill=tk.X)

            ttk.Label(link_frame, text="或复制链接到浏览器：").pack(anchor=tk.W)

            # 链接文本框（可复制）
            link_entry = ttk.Entry(link_frame, width=45)
            link_entry.insert(0, url)
            link_entry.pack(fill=tk.X, pady=5)
            link_entry.config(state='readonly')

            # 复制按钮
            def copy_link():
                self.clipboard_clear()
                self.clipboard_append(url)
                self.update()  # 确保剪贴板更新
                copy_btn.config(text="已复制!", state=tk.DISABLED)
                self.after(2000, lambda: copy_btn.config(text="复制链接", state=tk.NORMAL))

            copy_btn = ttk.Button(link_frame, text="复制链接", command=copy_link)
            copy_btn.pack(pady=5)

            # 状态
            self.status_label = ttk.Label(self, text="等待扫码...", foreground="blue")
            self.status_label.pack(pady=10)

            # 取消按钮
            cancel_btn = ttk.Button(self, text="取消", command=self.on_close)
            cancel_btn.pack(pady=10)

        except ImportError:
            # 如果没有安装 qrcode 库，显示链接
            ttk.Label(self, text="请访问以下链接登录：").pack(pady=20)
            link_entry = ttk.Entry(self, width=45)
            link_entry.insert(0, url)
            link_entry.pack(pady=5, padx=15)
            link_entry.config(state='readonly')

            def copy_link():
                self.clipboard_clear()
                self.clipboard_append(url)
                self.update()
                copy_btn.config(text="已复制!")

            copy_btn = ttk.Button(self, text="复制链接", command=copy_link)
            copy_btn.pack(pady=10)
            ttk.Button(self, text="关闭", command=self.on_close).pack(pady=10)

    def update_status(self, status: str, color: str = "blue"):
        """更新状态"""
        if hasattr(self, 'status_label') and self.status_label:
            self.status_label.configure(text=status, foreground=color)

    def on_close(self):
        """关闭对话框"""
        if self.on_close_callback:
            self.on_close_callback()
        self.destroy()


class BridgeClientApp:
    """桥接客户端 GUI 应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("OpenClaw MCP 桥接客户端")
        self.root.geometry("550x480")
        self.root.minsize(450, 430)

        # 配置
        self.config = load_config()

        # 客户端
        self.client: Optional[OpenClawBridgeClient] = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.client_thread: Optional[threading.Thread] = None

        # 会话列表
        self.sessions: List[Dict] = []

        # 扫码登录相关
        self.qr_dialog: Optional[QRCodeDialog] = None
        self.polling_session_id: Optional[str] = None
        self.polling_active = False

        # 创建界面
        self.create_widgets()

        # 加载配置到界面
        self.load_config_to_ui()

        # 自动刷新会话列表
        self.refresh_sessions()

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
        self.server_url_entry.grid(row=0, column=1, columnspan=2, sticky=tk.EW, padx=5, pady=5)

        # 设备MAC地址
        ttk.Label(config_frame, text="设备MAC地址:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.mac_address_var = tk.StringVar()
        self.mac_address_entry = ttk.Entry(config_frame, textvariable=self.mac_address_var, width=42)
        self.mac_address_entry.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)

        # 扫码绑定按钮
        self.scan_btn = ttk.Button(config_frame, text="选择设备", command=self.show_qr_code, width=10)
        self.scan_btn.grid(row=1, column=2, padx=5, pady=5)

        # 小龙虾会话 - 改为下拉选择
        ttk.Label(config_frame, text="小龙虾会话:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.session_combo = ttk.Combobox(config_frame, width=42, state="readonly")
        self.session_combo.grid(row=2, column=1, sticky=tk.EW, padx=5, pady=5)
        self.session_combo.bind("<<ComboboxSelected>>", self.on_session_selected)

        # 刷新会话按钮
        self.refresh_btn = ttk.Button(config_frame, text="刷新", command=self.refresh_sessions, width=6)
        self.refresh_btn.grid(row=2, column=2, padx=5, pady=5)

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
        self.mac_address_var.set(self.config.get("mac_address", ""))

    def get_server_base_url(self) -> str:
        """从 WebSocket URL 获取 HTTP 基础 URL"""
        ws_url = self.server_url_var.get().strip()
        if not ws_url:
            return "http://127.0.0.1:8000"

        # ws://host:port/path -> http://host:port
        # ws://host/path -> http://host (内网穿透场景，不带端口)
        parsed = urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port

        if port:
            return f"http://{host}:{port}"
        else:
            return f"http://{host}"

    def show_qr_code(self):
        """显示二维码进行扫码绑定"""
        base_url = self.get_server_base_url()

        try:
            # 创建登录会话（增加超时时间，适应内网穿透场景）
            response = requests.post(f"{base_url}/api/login-session/create", timeout=30)
            result = response.json()

            if not result.get("success"):
                messagebox.showerror("错误", "创建登录会话失败")
                return

            session_id = result["data"]["sessionId"]
            login_url = f"{base_url}/static/login.html?session={session_id}"

            logger.info(f"创建登录会话: {session_id}")
            logger.info(f"登录链接: {login_url}")

            # 显示二维码对话框
            self.qr_dialog = QRCodeDialog(self.root, login_url, on_close_callback=self.on_qr_dialog_close)
            self.polling_session_id = session_id
            self.polling_active = True

            # 开始轮询
            self.poll_login_result()

        except Exception as e:
            logger.error(f"创建二维码失败: {e}")
            messagebox.showerror("错误", f"创建二维码失败: {e}")

    def on_qr_dialog_close(self):
        """二维码对话框关闭回调"""
        self.polling_active = False
        self.polling_session_id = None
        self.qr_dialog = None

    def poll_login_result(self):
        """轮询登录结果"""
        if not self.polling_active or not self.polling_session_id:
            return

        if not self.qr_dialog or not self.qr_dialog.winfo_exists():
            self.polling_active = False
            return

        base_url = self.get_server_base_url()

        try:
            response = requests.get(
                f"{base_url}/api/login-session/result/{self.polling_session_id}",
                timeout=30
            )
            result = response.json()

            if result.get("success"):
                data = result.get("data", {})
                if data.get("confirmed") == "true":
                    mac_address = data.get("macAddress")
                    if mac_address:
                        logger.info(f"获取到 MAC 地址: {mac_address}")
                        self.mac_address_var.set(mac_address)
                        self.qr_dialog.update_status("绑定成功!", "green")
                        self.root.after(1000, self.close_qr_dialog)
                        return

                # 继续轮询
                self.root.after(2000, self.poll_login_result)
            else:
                # 会话过期
                self.qr_dialog.update_status("二维码已过期", "red")
                self.polling_active = False

        except Exception as e:
            logger.error(f"轮询登录结果失败: {e}")
            # 继续轮询
            self.root.after(3000, self.poll_login_result)

    def close_qr_dialog(self):
        """关闭二维码对话框"""
        self.polling_active = False
        if self.qr_dialog and self.qr_dialog.winfo_exists():
            self.qr_dialog.destroy()
        self.qr_dialog = None
        self.polling_session_id = None

    def refresh_sessions(self):
        """刷新会话列表"""
        self.refresh_btn.configure(state=tk.DISABLED)
        self.root.after(100, self._do_refresh_sessions)

    def _do_refresh_sessions(self):
        """执行刷新会话列表"""
        try:
            self.sessions = OpenClawBridgeClient.get_sessions_static()

            # 构建下拉选项
            combo_values = []
            for s in self.sessions:
                combo_values.append(s["display_name"])

            self.session_combo['values'] = combo_values

            if self.sessions:
                # 尝试恢复之前选择的会话
                saved_session_id = self.config.get("session_id", "")
                selected_index = 0

                for i, s in enumerate(self.sessions):
                    if s["session_id"] == saved_session_id:
                        selected_index = i
                        break

                self.session_combo.current(selected_index)
                logger.info(f"已加载 {len(self.sessions)} 个会话")
            else:
                self.session_combo.set("未找到会话")
                logger.warning("未找到任何会话，请先在小龙虾中创建会话")

        except Exception as e:
            logger.error(f"刷新会话列表失败: {e}")
            self.session_combo['values'] = ["获取失败"]
            self.session_combo.current(0)
        finally:
            self.refresh_btn.configure(state=tk.NORMAL)

    def on_session_selected(self, event):
        """会话选择事件"""
        index = self.session_combo.current()
        if 0 <= index < len(self.sessions):
            session = self.sessions[index]
            logger.info(f"已选择会话: {session['display_name']} (ID: {session['session_id'][:8]}...)")

    def get_selected_session_id(self) -> str:
        """获取选中的会话ID"""
        index = self.session_combo.current()
        if 0 <= index < len(self.sessions):
            return self.sessions[index]["session_id"]
        return ""

    def save_current_config(self):
        """保存当前配置"""
        config = {
            "server_url": self.server_url_var.get(),
            "mac_address": self.mac_address_var.get(),
            "session_id": self.get_selected_session_id()
        }
        save_config(config)
        self.config = config
        messagebox.showinfo("成功", "配置已保存")

    def connect(self):
        """连接到服务器"""
        server_url = self.server_url_var.get().strip()
        mac_address = self.mac_address_var.get().strip()
        session_id = self.get_selected_session_id()

        # 验证输入
        if not server_url:
            messagebox.showerror("错误", "请输入服务器地址")
            return
        if not mac_address:
            messagebox.showerror("错误", "请输入设备MAC地址或点击扫码绑定")
            return
        if not session_id:
            messagebox.showerror("错误", "请选择一个会话")
            return

        # 更新状态
        self.update_status("正在连接...", "orange")
        self.connect_btn.configure(state=tk.DISABLED)

        # 创建客户端，传入回调函数（OpenClaw路径自动检测）
        self.client = OpenClawBridgeClient(
            server_url, mac_address, session_id,
            on_connected=self.on_connected,
            on_disconnected=self.on_disconnected
        )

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
        if self.client and self.client.running:
            self.client.running = False
            if self.loop and not self.loop.is_closed():
                try:
                    asyncio.run_coroutine_threadsafe(self.client.disconnect(), self.loop)
                except Exception as e:
                    logger.error(f"断开连接异常: {e}")

        self.update_status("未连接", "red")
        self.client_id_label.configure(text="-")
        self.connect_btn.configure(state=tk.NORMAL)
        self.disconnect_btn.configure(state=tk.DISABLED)

    def on_connected(self):
        """连接成功回调"""
        self.update_status("已连接", "green")

    def on_disconnected(self):
        """连接断开回调"""
        self.update_status("未连接", "red")
        self.client_id_label.configure(text="-")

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
        self.polling_active = False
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
