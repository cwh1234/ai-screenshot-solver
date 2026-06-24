"""
OCR 文本提取器 - 从截图中提取文字内容
使用 pytesseract (Tesseract OCR) 作为主引擎，支持中英文
如果 Tesseract 未安装，回退到纯文本模式
"""
import os
import sys
import warnings


def _find_tesseract():
    """查找 Tesseract 安装路径"""
    # 常见安装路径
    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\Administrator\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
        r"C:\Tesseract-OCR\tesseract.exe",
    ]
    # 也检查 PATH
    import shutil
    path_tesseract = shutil.which("tesseract")
    if path_tesseract:
        return path_tesseract

    for p in possible_paths:
        if os.path.exists(p):
            return p
    return None


def _preprocess_image(img):
    """
    图像预处理 — 提升 OCR 识别准确率
    1. 转灰度
    2. 增强对比度
    3. 锐化
    """
    from PIL import ImageFilter, ImageEnhance

    # 转灰度（去除颜色干扰）
    img = img.convert("L")

    # 增强对比度（让文字更清晰）
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)

    # 轻微锐化（增强边缘）
    img = img.filter(ImageFilter.SHARPEN)

    return img


def extract_text_from_image(image_path, lang="chi_sim+eng"):
    """
    从图片中提取文字

    参数:
        image_path: 图片文件路径
        lang: OCR 语言（默认中英文）

    返回:
        str: 提取的文字内容，如果 OCR 不可用则返回提示信息
    """
    tesseract_path = _find_tesseract()

    if tesseract_path is None:
        return _ocr_unavailable_message(image_path)

    try:
        import pytesseract
        from PIL import Image

        pytesseract.pytesseract.tesseract_cmd = tesseract_path

        img = Image.open(image_path)
        original_w, original_h = img.size
        print(f"[OCR] 原始图片尺寸: {original_w}x{original_h}")

        # 缩放：大图缩小以提升 OCR 速度（2000px 足够识别文字）
        w, h = img.size
        max_dim = 2000
        if w > max_dim or h > max_dim:
            ratio = max_dim / max(w, h)
            img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
            print(f"[OCR] 图片已缩放至: {img.size[0]}x{img.size[1]}")

        # 图像预处理（灰度 + 对比度增强 + 锐化）
        img = _preprocess_image(img)

        # OCR 识别（使用 PSM 模式：自动检测页面布局）
        text = pytesseract.image_to_string(img, lang=lang, config="--psm 3")

        if text.strip():
            print(f"[OCR] 成功提取 {len(text)} 个字符")
            return text.strip()
        else:
            print("[OCR] 未识别到文字内容")
            return "[OCR 未能从图片中识别到文字，以下是图片信息]\n" + _ocr_unavailable_message(image_path)

    except ImportError:
        return _ocr_unavailable_message(image_path)
    except Exception as e:
        print(f"[OCR] 识别失败: {e}")
        return f"[OCR 识别出错: {e}]\n\n" + _ocr_unavailable_message(image_path)


def _ocr_unavailable_message(image_path):
    """OCR 不可用时的回退消息"""
    filename = os.path.basename(image_path)
    size_kb = os.path.getsize(image_path) / 1024 if os.path.exists(image_path) else 0
    return (
        f"(图片文件: {filename}, 大小: {size_kb:.0f}KB)\n"
        f"注意: 当前未安装 Tesseract OCR，无法自动提取图片中的文字。\n"
        f"请安装 Tesseract OCR 以启用图片文字识别功能:\n"
        f"  1. 下载: https://github.com/UB-Mannheim/tesseract/wiki\n"
        f"  2. 安装时勾选中文语言包 (Chinese Simplified)\n"
        f"  3. 安装 pytesseract: pip install pytesseract"
    )


def is_ocr_available():
    """检查 OCR 是否可用"""
    return _find_tesseract() is not None
