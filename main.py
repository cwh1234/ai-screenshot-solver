"""
主入口 - 启动截图助手
  - 全局热键监听（全屏截图 + 区域截图）
  - DeepSeek API 集成
  - Web 服务器（手机查看回复）
"""
import os
import sys
import time
import ctypes
import threading

# ---- 确保在正确目录下运行（PyInstaller 兼容） ----
if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))


def is_admin():
    """检查是否以管理员权限运行（Windows）"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def check_admin_and_relaunch():
    """
    检查管理员权限。
    如果没有管理员权限，尝试以管理员身份重新运行。
    全局热键（keyboard 库）在 Windows 上需要管理员权限。
    """
    if sys.platform != "win32":
        return True  # 非 Windows 不需要检查

    if is_admin():
        return True

    print("=" * 50)
    print("  ⚠ 需要管理员权限才能使用全局热键功能")
    print("  正在尝试以管理员身份重新启动...")
    print("=" * 50)

    try:
        # 以管理员身份重新启动
        if getattr(sys, 'frozen', False):
            # PyInstaller 打包的 EXE
            ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                sys.executable,
                None,
                None,
                1,  # SW_SHOWNORMAL
            )
        else:
            # Python 脚本
            ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                sys.executable,
                f'"{__file__}"',
                os.path.dirname(__file__),
                1,
            )
        sys.exit(0)
    except Exception as e:
        print(f"无法获取管理员权限: {e}")
        print("热键功能可能无法正常工作。")
        print("请右键以管理员身份运行此程序。")
        input("按 Enter 继续（热键可能不可用）...")
        return False


def print_banner():
    """打印启动横幅"""
    from web_server import get_local_ip, WEB_PORT
    from config import get_current_model, get_model_count, MODEL_SWITCH_HOTKEY
    local_ip = get_local_ip()
    current_model = get_current_model()
    print(f"""
╔══════════════════════════════════════════════════╗
║        📸 AI 截图助手 v2.0                       ║
║                                                  ║
║  功能:                                           ║
║    ⌨  全屏截图: Ctrl+Alt 或 Shift+A              ║
║    🖱  区域截图: 鼠标左键长按3秒选两点             ║
║    🔄 切换模型: {MODEL_SWITCH_HOTKEY} ({get_model_count()}个模型可用)""".ljust(62) + "║\n" +
    f"""║    🤖 当前模型: {current_model['display_name']}""".ljust(62) + "║\n" +
    f"""║    📱 手机查看: http://{local_ip}:{WEB_PORT}""".ljust(62) + "║\n" +
    """║    🔇 截图静音模式                              ║
║                                                  ║""")
    print("║  按 Ctrl+C 退出程序                              ║")
    print("╚══════════════════════════════════════════════════╝")


def main():
    """主函数"""

    # ---- 检查管理员权限 ----
    check_admin_and_relaunch()

    # ---- 延迟导入，避免权限提升前的导入错误 ----
    from hotkey_manager import hotkey_manager
    from web_server import start_web_server

    print_banner()

    # ---- 启动 Web 服务器 ----
    web_thread = start_web_server()

    # ---- 启动热键监听 ----
    hotkey_manager.start()

    print("[系统] ✅ 所有服务已启动，等待截图操作...\n")

    # ---- 主线程保持运行 ----
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[系统] 正在关闭...")
    finally:
        hotkey_manager.stop()
        print("[系统] 程序已退出")


if __name__ == "__main__":
    main()
