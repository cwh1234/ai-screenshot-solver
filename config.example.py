"""
配置文件模板 - 复制为 config.py 并填入你的 API Key

使用方法:
    cp config.example.py config.py
    然后编辑 config.py，填入真实的 API Key
"""
import os
import sys

# ---- 路径处理（兼容 PyInstaller 打包） ----
if getattr(sys, 'frozen', False):
    RESOURCES_DIR = sys._MEIPASS
    DATA_DIR = os.path.dirname(sys.executable)
else:
    RESOURCES_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = RESOURCES_DIR

# 截图保存目录
SCREENSHOTS_DIR = os.path.join(DATA_DIR, 'screenshots')
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 模板目录
TEMPLATES_DIR = os.path.join(RESOURCES_DIR, 'templates')

# ---- 提示词配置 ----
DEFAULT_PROMPT = """请根据截图中的题目，按以下格式回复：

### 答案
直接给出最终答案（一句话，如选项字母、数字、或简短结论）

### 解析
简要说明解题要点（控制在200字以内，抓住关键步骤即可）

注意：
- 数学公式请用LaTeX格式（如 $\\frac{1}{2}$）
- 不要复述原题，直接给出答案和解析"""

TEXT_MODEL_PROMPT = """你是一个答题助手。以下是通过OCR识别从截图中提取的文字内容。

请按以下格式回复：

### 答案
直接给出最终答案（一句话）

### 解析
简要说明解题要点（控制在200字以内）

重要规则：
- OCR识别可能产生乱码或错字，请根据上下文和常识**智能推断**原题的真实内容，不要直接使用明显错误的OCR文字
- 如果OCR文字严重残缺无法判断题目，请回复"OCR识别失败，建议切换到视觉模型（按Shift+C）"，**不要瞎猜**
- 数学公式请用LaTeX格式
- 不要复述OCR原文，直接给出答案和解析"""

# ---- 截图热键配置 ----
FULLSCREEN_HOTKEY_1 = "ctrl+alt"
FULLSCREEN_HOTKEY_2 = "shift+a"
MODEL_SWITCH_HOTKEY = "shift+c"

# 区域截图: 鼠标左键长按秒数
MOUSE_LONG_PRESS_SECONDS = 3.0

# ---- 声音配置 ----
SOUND_ENABLED = False

# ---- Web 服务器配置 ----
WEB_HOST = "0.0.0.0"
WEB_PORT = 5000

# ---- 会话存储 ----
CONVERSATION_FILE = os.path.join(DATA_DIR, 'conversations.json')

# ============================================================
# 模型配置 - 请填入你的 API Key
# ============================================================
MODELS = [
    {
        "name": "doubao-seed-1-6-vision-250815",
        "display_name": "Doubao Seed 1.6 Vision",
        "api_base": "https://ark.cn-beijing.volces.com/api/v3/responses",
        "api_key": "你的豆包API-Key",  # ← 替换为真实 Key
        "type": "doubao",
        "vision": True,
    },
    {
        "name": "deepseek-v4-pro",
        "display_name": "DeepSeek V4 Pro",
        "api_base": "https://api.deepseek.com/v1",
        "api_key": "你的DeepSeek-API-Key",  # ← 替换为真实 Key
        "type": "openai",
        "vision": False,
    },
]

# 当前使用的模型索引
_current_model_index = 0


def get_current_model():
    return MODELS[_current_model_index]


def get_current_model_index():
    return _current_model_index


def switch_to_next_model():
    global _current_model_index
    _current_model_index = (_current_model_index + 1) % len(MODELS)
    return MODELS[_current_model_index]


def get_model_count():
    return len(MODELS)


# ---- 向后兼容 ----
DEEPSEEK_API_KEY = MODELS[1]["api_key"]
DEEPSEEK_API_BASE = MODELS[1]["api_base"]
DEEPSEEK_MODEL = MODELS[1]["name"]
