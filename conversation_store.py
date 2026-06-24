"""
会话存储 - 管理截图和 DeepSeek 回复的历史记录
"""
import json
import os
import time
from threading import Lock
from config import CONVERSATION_FILE
from ocr_extractor import is_ocr_available


class ConversationStore:
    """线程安全的会话存储"""

    def __init__(self):
        self._lock = Lock()
        self._conversations = []
        self._load_from_disk()

    def _load_from_disk(self):
        """从磁盘加载历史记录"""
        if os.path.exists(CONVERSATION_FILE):
            try:
                with open(CONVERSATION_FILE, "r", encoding="utf-8") as f:
                    self._conversations = json.load(f)
                print(f"[存储] 已加载 {len(self._conversations)} 条历史记录")
            except (json.JSONDecodeError, IOError) as e:
                print(f"[存储] 加载历史记录失败: {e}")
                self._conversations = []

    def _save_to_disk(self):
        """保存到磁盘"""
        try:
            with open(CONVERSATION_FILE, "w", encoding="utf-8") as f:
                json.dump(self._conversations, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"[存储] 保存失败: {e}")

    def add(self, screenshot_path, prompt, deepseek_response, model, success, error=None, ocr_text=""):
        """
        添加一条新的会话记录

        参数:
            screenshot_path: 截图文件路径
            prompt: 使用的提示词
            deepseek_response: DeepSeek 的回复
            model: 使用的模型
            success: API 调用是否成功
            error: 错误信息（如果有）
            ocr_text: OCR 从截图中提取的文字
        """
        record = {
            "id": int(time.time() * 1000),  # 使用时间戳作为 ID
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "screenshot_path": screenshot_path,
            "screenshot_filename": os.path.basename(screenshot_path) if screenshot_path else "",
            "prompt": prompt,
            "response": deepseek_response,
            "model": model,
            "success": success,
            "error": error,
            "ocr_text": ocr_text,
            "ocr_available": is_ocr_available(),
        }

        with self._lock:
            self._conversations.append(record)
            self._save_to_disk()

        print(f"[存储] 已添加记录 #{record['id']}")

    def get_all(self, limit=50):
        """获取最近的 N 条记录（倒序，最新的在前）"""
        with self._lock:
            return list(reversed(self._conversations))[:limit]

    def get_by_id(self, record_id):
        """根据 ID 获取记录"""
        with self._lock:
            for conv in self._conversations:
                if conv["id"] == record_id:
                    return conv
        return None

    def clear(self):
        """清空所有记录"""
        with self._lock:
            self._conversations = []
            self._save_to_disk()
        print("[存储] 已清空所有记录")

    @property
    def count(self):
        with self._lock:
            return len(self._conversations)


# 全局单例
store = ConversationStore()
