"""
多模型 API 客户端
支持多种 AI 模型后端：
  - DeepSeek (OpenAI 兼容接口) — 文本模式，通过 OCR 提取文字后发送
  - 豆包 Doubao Seed 1.6 Vision — 视觉模型，直接发送图片
"""
import os
import ssl
import json
import base64
import urllib.request
import urllib.error
from openai import OpenAI
from config import get_current_model, DEFAULT_PROMPT
from ocr_extractor import extract_text_from_image


# ---- SSL 上下文（解决 Windows 上根证书缺失问题） ----
def _get_ssl_context():
    """创建 SSL 上下文，兼容 Windows 缺少根证书的情况"""
    # 方案1: 优先使用 certifi 证书包
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
        return ctx
    except (ImportError, Exception):
        pass

    # 方案2: 使用系统默认证书（Windows 证书存储）
    try:
        ctx = ssl.create_default_context()
        ctx.load_default_certs()
        return ctx
    except Exception:
        pass

    # 方案3: 最后回退 — 跳过证书验证
    # 适用于 Python 在 Windows 上无法找到根证书的情况
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


_ssl_context = _get_ssl_context()


# ---- OpenAI 兼容客户端缓存 ----
_openai_clients = {}


def _get_openai_client(api_base, api_key):
    """获取或创建 OpenAI 兼容客户端（按 api_base 缓存）"""
    cache_key = f"{api_base}:{api_key}"
    if cache_key not in _openai_clients:
        _openai_clients[cache_key] = OpenAI(
            api_key=api_key,
            base_url=api_base,
        )
    return _openai_clients[cache_key]


# ============================================================
# DeepSeek 客户端 (OpenAI 兼容, 纯文本)
# ============================================================

def _send_to_deepseek(image_path, prompt, model_config):
    """
    通过 DeepSeek API 分析截图
    工作流程:
      1. OCR 提取文字
      2. 文字 + 提示词 → DeepSeek API
    """
    if not os.path.exists(image_path):
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": f"图片文件不存在: {image_path}",
        }

    # 步骤1: OCR 提取文字
    print(f"[OCR] 正在从图片提取文字: {os.path.basename(image_path)}")
    ocr_text = extract_text_from_image(image_path)

    # 步骤2: 构建消息并发送
    combined_message = f"{prompt}\n\n以下是截图中识别到的文字内容：\n\n{ocr_text}"

    print(f"[DeepSeek] 正在发送请求... 模型: {model_config['name']}")

    try:
        client = _get_openai_client(model_config["api_base"], model_config["api_key"])
        response = client.chat.completions.create(
            model=model_config["name"],
            messages=[
                {"role": "user", "content": combined_message},
            ],
            max_tokens=4096,
        )

        answer = response.choices[0].message.content
        print(f"[DeepSeek] 收到回复 ({len(answer)} 字符)")

        return {
            "success": True,
            "response": answer,
            "model": response.model or model_config["name"],
            "ocr_text": ocr_text,
            "error": None,
        }

    except Exception as e:
        error_msg = str(e)
        print(f"[DeepSeek] API 调用失败: {error_msg}")
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": ocr_text,
            "error": error_msg,
        }


# ============================================================
# 豆包 Doubao 客户端 (Vision API, 直接图片输入)
# ============================================================

def _image_to_base64_data_uri(image_path):
    """将本地图片转换为 base64 data URI"""
    with open(image_path, "rb") as f:
        image_data = f.read()
    # 检测图片格式
    ext = os.path.splitext(image_path)[1].lower()
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".bmp": "image/bmp", ".gif": "image/gif"}
    mime_type = mime_map.get(ext, "image/png")
    b64 = base64.b64encode(image_data).decode("utf-8")
    return f"data:{mime_type};base64,{b64}"


def _send_to_doubao(image_path, prompt, model_config):
    """
    通过豆包 Doubao Vision API 分析截图
    工作流程:
      1. 将图片转为 base64 data URI
      2. 图片 + 提示词直接发送给豆包 API（无需 OCR）
    """
    if not os.path.exists(image_path):
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": f"图片文件不存在: {image_path}",
        }

    # 步骤1: 图片转 base64
    print(f"[Doubao] 正在编码图片: {os.path.basename(image_path)}")
    try:
        image_uri = _image_to_base64_data_uri(image_path)
        file_size_kb = os.path.getsize(image_path) / 1024
        print(f"[Doubao] 图片已编码 ({file_size_kb:.0f}KB)")
    except Exception as e:
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": f"图片编码失败: {e}",
        }

    # 步骤2: 构建请求体
    request_body = {
        "model": model_config["name"],
        "input": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_image",
                        "image_url": image_uri,
                    },
                    {
                        "type": "input_text",
                        "text": prompt,
                    },
                ],
            }
        ],
    }

    # 步骤3: 发送 HTTP 请求
    api_url = model_config["api_base"]
    print(f"[Doubao] 正在发送请求... 模型: {model_config['name']}")

    try:
        data = json.dumps(request_body).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=data,
            headers={
                "Authorization": f"Bearer {model_config['api_key']}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=120, context=_ssl_context) as resp:
            response_data = json.loads(resp.read().decode("utf-8"))

        # 步骤4: 解析响应
        # 豆包 Responses API 返回格式:
        # { "output": [{ "role": "assistant", "content": [{ "type": "output_text", "text": "..." }] }] }
        answer = ""
        if "output" in response_data:
            for item in response_data["output"]:
                if item.get("role") == "assistant":
                    for content_item in item.get("content", []):
                        if content_item.get("type") == "output_text":
                            answer += content_item.get("text", "")

        if not answer:
            # 尝试其他可能的响应格式
            if "choices" in response_data:
                answer = response_data["choices"][0].get("message", {}).get("content", "")
            elif "data" in response_data:
                answer = str(response_data["data"])
            else:
                answer = json.dumps(response_data, ensure_ascii=False, indent=2)

        print(f"[Doubao] 收到回复 ({len(answer)} 字符)")

        return {
            "success": True,
            "response": answer,
            "model": response_data.get("model", model_config["name"]),
            "ocr_text": "",  # 视觉模型无需 OCR
            "error": None,
        }

    except urllib.error.HTTPError as e:
        error_body = ""
        try:
            error_body = e.read().decode("utf-8")
        except Exception:
            pass
        error_msg = f"HTTP {e.code}: {e.reason}"
        if error_body:
            error_msg += f" — {error_body[:500]}"
        print(f"[Doubao] API 调用失败: {error_msg}")
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": error_msg,
        }
    except urllib.error.URLError as e:
        error_msg = f"网络错误: {e.reason}"
        print(f"[Doubao] API 调用失败: {error_msg}")
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": error_msg,
        }
    except Exception as e:
        error_msg = str(e)
        print(f"[Doubao] API 调用失败: {error_msg}")
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": error_msg,
        }


# ============================================================
# 统一入口 — 根据当前模型自动分发
# ============================================================

# 模型类型 → 处理函数映射
_MODEL_HANDLERS = {
    "openai": _send_to_deepseek,
    "doubao": _send_to_doubao,
}


def send_to_model(image_path, prompt=None):
    """
    将截图发送到当前激活的 AI 模型进行分析

    根据模型的 type 字段自动选择处理方式:
      - "openai": 使用 OpenAI 兼容接口（OCR → 文本）
      - "doubao": 使用豆包 Vision API（直接图片输入）

    参数:
        image_path: 截图文件路径
        prompt: 提示词（为 None 时根据模型类型自动选择）

    返回:
        dict: {"success": bool, "response": str, "model": str, "ocr_text": str, "error": str}
    """
    from config import DEFAULT_PROMPT, TEXT_MODEL_PROMPT

    model_config = get_current_model()
    model_type = model_config.get("type", "openai")
    handler = _MODEL_HANDLERS.get(model_type)

    if handler is None:
        return {
            "success": False,
            "response": "",
            "model": model_config["name"],
            "ocr_text": "",
            "error": f"不支持的模型类型: {model_type}",
        }

    # 根据模型类型自动选择提示词
    if prompt is None:
        if model_config.get("vision", False):
            prompt = DEFAULT_PROMPT          # 视觉模型：直接看图
        else:
            prompt = TEXT_MODEL_PROMPT        # 文本模型：OCR 文字输入

    print(f"[模型] 当前使用: {model_config['display_name']} ({model_config['name']})")
    return handler(image_path, prompt, model_config)


# ---- 向后兼容：保留旧的函数名 ----
def send_to_deepseek(image_path, prompt=DEFAULT_PROMPT):
    """向后兼容的旧函数名，实际调用 send_to_model"""
    return send_to_model(image_path, prompt)
