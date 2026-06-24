"""
热键管理器 - 全局键盘热键 + 鼠标长按检测
"""
import time
import threading
import keyboard
from pynput import mouse

from config import (
    FULLSCREEN_HOTKEY_1,
    FULLSCREEN_HOTKEY_2,
    MODEL_SWITCH_HOTKEY,
    MOUSE_LONG_PRESS_SECONDS,
    get_current_model,
    switch_to_next_model,
    get_model_count,
)
from screenshot_manager import (
    take_full_screenshot,
    take_region_screenshot,
    beep_ok,
    beep_start,
    beep_done,
    beep_error,
    beep_warning,
)
from deepseek_client import send_to_model


class HotkeyManager:
    """全局热键和鼠标手势管理器"""

    def __init__(self, on_screenshot_callback=None):
        """
        参数:
            on_screenshot_callback: 截图并获取回复后的回调函数
                签名: callback(screenshot_path, response_text, success)
        """
        self.on_screenshot_callback = on_screenshot_callback

        # 鼠标长按状态
        self._mouse_press_time = None
        self._mouse_press_pos = None
        self._start_point = None
        self._end_point = None
        self._mouse_listener = None

        # 热键去重
        self._last_trigger_time = 0
        self._trigger_cooldown = 2.0  # 2秒冷却

        # 运行状态
        self._running = False

    def start(self):
        """启动所有监听器"""
        self._running = True

        # 启动键盘热键监听（在独立线程中）
        keyboard_thread = threading.Thread(target=self._setup_keyboard_hooks, daemon=True)
        keyboard_thread.start()

        # 启动鼠标监听（在独立线程中）
        mouse_thread = threading.Thread(target=self._setup_mouse_listener, daemon=True)
        mouse_thread.start()

        model = get_current_model()
        print("[热键] 监听已启动")
        print(f"  - 全屏截图: {FULLSCREEN_HOTKEY_1} 或 {FULLSCREEN_HOTKEY_2}")
        print(f"  - 区域截图: 鼠标左键长按 {MOUSE_LONG_PRESS_SECONDS} 秒选择起点，再长按 {MOUSE_LONG_PRESS_SECONDS} 秒选择终点")
        print(f"  - 切换模型: {MODEL_SWITCH_HOTKEY} (当前: {model['display_name']}, 共 {get_model_count()} 个模型)")

    def stop(self):
        """停止所有监听器"""
        self._running = False
        if self._mouse_listener:
            self._mouse_listener.stop()
        keyboard.unhook_all()
        print("[热键] 监听已停止")

    def _can_trigger(self):
        """检查是否可以触发（防止重复触发）"""
        now = time.time()
        if now - self._last_trigger_time < self._trigger_cooldown:
            return False
        self._last_trigger_time = now
        return True

    # ==================== 键盘热键 ====================

    def _setup_keyboard_hooks(self):
        """设置键盘热键"""

        # 方式1: Ctrl+Alt 组合键
        # 监听 ctrl 和 alt 同时按下
        ctrl_held = False
        alt_held = False
        ctrl_alt_triggered = False

        def on_key_event(e):
            nonlocal ctrl_held, alt_held, ctrl_alt_triggered

            if e.name in ('ctrl', 'left ctrl', 'right ctrl'):
                ctrl_held = (e.event_type == 'down')
            elif e.name in ('alt', 'left alt', 'right alt'):
                alt_held = (e.event_type == 'down')

            # 检测 Ctrl+Alt 同时按下
            if ctrl_held and alt_held and not ctrl_alt_triggered:
                ctrl_alt_triggered = True
                self._on_fullscreen_trigger("Ctrl+Alt")
            elif not (ctrl_held and alt_held):
                ctrl_alt_triggered = False

        keyboard.hook(on_key_event)

        # 方式2: Shift+A 热键
        keyboard.add_hotkey(FULLSCREEN_HOTKEY_2, lambda: self._on_fullscreen_trigger("Shift+A"))

        # 方式3: Shift+C 热键 — 切换模型
        keyboard.add_hotkey(MODEL_SWITCH_HOTKEY, self._on_model_switch)

        # 保持线程存活
        while self._running:
            time.sleep(0.1)

    def _on_fullscreen_trigger(self, source):
        """全屏截图触发"""
        if not self._can_trigger():
            print(f"[热键] {source} 触发过于频繁，已忽略")
            return

        print(f"[热键] {source} 触发全屏截图")
        beep_start()

        # 在新线程中处理，避免阻塞键盘监听
        threading.Thread(target=self._process_full_screenshot, daemon=True).start()

    def _on_model_switch(self):
        """切换模型热键触发"""
        if not self._can_trigger():
            print(f"[热键] {MODEL_SWITCH_HOTKEY} 触发过于频繁，已忽略")
            return

        new_model = switch_to_next_model()
        print(f"[热键] 模型已切换: {new_model['display_name']} ({new_model['name']})")
        print(f"[热键] 当前模型 {'支持' if new_model['vision'] else '不支持'}直接图片输入")
        beep_ok()

    def _process_full_screenshot(self):
        """处理全屏截图 → 发送到 AI 模型"""
        try:
            filepath, img = take_full_screenshot()
            if filepath:
                beep_ok()
                self._send_and_notify(filepath)
        except Exception as e:
            print(f"[截图] 全屏截图失败: {e}")
            beep_error()

    # ==================== 鼠标长按检测 ====================

    def _setup_mouse_listener(self):
        """设置鼠标长按监听"""
        with mouse.Listener(
            on_click=self._on_mouse_click
        ) as self._mouse_listener:
            self._mouse_listener.join()

    def _on_mouse_click(self, x, y, button, pressed):
        """鼠标点击事件处理"""
        if button != mouse.Button.left:
            return

        if pressed:
            # 鼠标按下 - 记录时间和位置
            self._mouse_press_time = time.time()
            self._mouse_press_pos = (x, y)
        else:
            # 鼠标释放 - 检查是否长按
            if self._mouse_press_time is not None:
                duration = time.time() - self._mouse_press_time
                if duration >= MOUSE_LONG_PRESS_SECONDS:
                    # 长按检测成功
                    self._on_long_press_detected(self._mouse_press_pos)
                self._mouse_press_time = None
                self._mouse_press_pos = None

    def _on_long_press_detected(self, position):
        """长按检测成功"""
        x, y = position

        if self._start_point is None:
            # 第一次长按 - 设置起点
            self._start_point = (x, y)
            beep_ok()
            print(f"[鼠标] 区域截图起点已设定: ({x}, {y})")
            print(f"[鼠标] 请移动到终点位置，再次长按鼠标左键 {MOUSE_LONG_PRESS_SECONDS} 秒")

        else:
            # 第二次长按 - 设置终点并截图
            self._end_point = (x, y)
            beep_start()
            print(f"[鼠标] 区域截图终点已设定: ({x}, {y})")

            # 立即捕获坐标（避免线程竞态）
            x1, y1 = self._start_point
            x2, y2 = self._end_point

            # 重置状态
            self._start_point = None
            self._end_point = None

            # 在新线程中处理截图
            threading.Thread(
                target=self._process_region_screenshot,
                args=(x1, y1, x2, y2),
                daemon=True,
            ).start()

    def _process_region_screenshot(self, x1, y1, x2, y2):
        """处理区域截图 → 发送到 AI 模型"""
        try:
            filepath, img = take_region_screenshot(x1, y1, x2, y2)
            if filepath:
                beep_done()
                self._send_and_notify(filepath)
        except Exception as e:
            print(f"[截图] 区域截图失败: {e}")
            beep_error()

    # ==================== 发送到 AI 模型 ====================

    def _send_and_notify(self, filepath):
        """发送截图到当前激活的 AI 模型并触发回调"""
        from config import DEFAULT_PROMPT, TEXT_MODEL_PROMPT
        from conversation_store import store

        model = get_current_model()

        # 根据模型类型选择提示词（视觉模型 vs 文本模型）
        if model.get("vision", False):
            prompt = DEFAULT_PROMPT      # 视觉模型直接看图
        else:
            prompt = TEXT_MODEL_PROMPT   # 文本模型通过 OCR

        # 发送到 AI 模型
        result = send_to_model(filepath, prompt)

        # 存储到会话记录
        record_id = int(time.time() * 1000)
        store.add(
            screenshot_path=filepath,
            prompt=prompt,
            deepseek_response=result.get("response", ""),
            model=model["display_name"],
            success=result.get("success", False),
            error=result.get("error"),
            ocr_text=result.get("ocr_text", ""),
        )

        # 推送 SSE 通知到 Web 客户端
        try:
            from web_server import notify_new_conversation
            notify_new_conversation(record_id)
        except Exception:
            pass  # Web 服务器可能尚未启动

        # 播放提示音
        if result["success"]:
            beep_done()
            print(f"[完成] {model['display_name']} 回复已收到")
        else:
            beep_error()
            print(f"[失败] {result.get('error', '未知错误')}")

        # 触发回调（用于更新 UI 等）
        if self.on_screenshot_callback:
            try:
                self.on_screenshot_callback(
                    filepath,
                    result.get("response", ""),
                    result.get("success", False),
                )
            except Exception as e:
                print(f"[回调] 执行失败: {e}")


# 全局实例
hotkey_manager = HotkeyManager()
