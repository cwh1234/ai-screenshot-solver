"""
截图管理器 - 全屏截图和区域截图
使用 mss 进行高速截图，PIL 进行图像处理
"""
import os
import time
import uuid
import winsound
from PIL import Image
import mss
from config import SCREENSHOTS_DIR, SOUND_ENABLED


def _generate_filename(prefix="screenshot"):
    """生成唯一的截图文件名"""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{prefix}_{timestamp}_{unique_id}.png"
    return os.path.join(SCREENSHOTS_DIR, filename)


def take_full_screenshot():
    """
    全屏截图 - 捕获所有显示器
    返回: (filepath, PIL.Image)
    """
    with mss.mss() as sct:
        # 捕获所有显示器
        monitor = sct.monitors[0]  # 0 = 所有显示器合并
        screenshot = sct.grab(monitor)
        # 转换为 PIL Image
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        filepath = _generate_filename("full")
        img.save(filepath, "PNG")
        print(f"[截图] 全屏截图已保存: {filepath}")
        return filepath, img


def take_region_screenshot(x1, y1, x2, y2):
    """
    区域截图 - 捕获指定矩形区域
    x1, y1: 左上角坐标
    x2, y2: 右下角坐标
    返回: (filepath, PIL.Image)
    """
    # 确保坐标顺序正确
    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)

    if width < 10 or height < 10:
        print("[截图] 选区太小，已取消")
        if SOUND_ENABLED:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        return None, None

    with mss.mss() as sct:
        monitor = {
            "left": left,
            "top": top,
            "width": width,
            "height": height,
        }
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        filepath = _generate_filename("region")
        img.save(filepath, "PNG")
        print(f"[截图] 区域截图已保存: {filepath} ({width}x{height})")
        return filepath, img


def beep_ok():
    """发出成功提示音（根据 SOUND_ENABLED 配置决定是否播放）"""
    if SOUND_ENABLED:
        winsound.Beep(1000, 200)


def beep_start():
    """发出开始提示音（根据 SOUND_ENABLED 配置决定是否播放）"""
    if SOUND_ENABLED:
        winsound.Beep(800, 300)


def beep_done():
    """发出完成提示音（根据 SOUND_ENABLED 配置决定是否播放）"""
    if SOUND_ENABLED:
        winsound.Beep(1200, 150)
        time.sleep(0.1)
        winsound.Beep(1200, 150)


def beep_error():
    """发出错误提示音（根据 SOUND_ENABLED 配置决定是否播放）"""
    if SOUND_ENABLED:
        winsound.MessageBeep(winsound.MB_ICONHAND)


def beep_warning():
    """发出警告提示音（根据 SOUND_ENABLED 配置决定是否播放）"""
    if SOUND_ENABLED:
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
