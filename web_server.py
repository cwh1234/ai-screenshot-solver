"""
Web 服务器 - 提供手机端查看 DeepSeek 回复的网页
使用 Flask 框架，在同一网络下可通过手机浏览器访问
支持 SSE (Server-Sent Events) 实时推送新回复
"""
import os
import json
import socket
import queue
import time
from flask import Flask, render_template, send_from_directory, jsonify, request, Response
from config import WEB_HOST, WEB_PORT, SCREENSHOTS_DIR, TEMPLATES_DIR
from conversation_store import store

# 创建 Flask 应用
app = Flask(__name__, template_folder=TEMPLATES_DIR)

# SSE 事件队列 — 用于实时推送新回复通知
_event_queue = queue.Queue()


def notify_new_conversation(record_id):
    """通知所有 SSE 客户端有新回复（由 hotkey_manager 调用）"""
    _event_queue.put({"event": "new_reply", "id": record_id})


# ---- 页面路由 ----

@app.route('/')
def index():
    """主页 - 显示会话历史"""
    return render_template('index.html')


# ---- API 路由 ----

@app.route('/api/current-model')
def api_current_model():
    """API: 获取当前使用的模型信息"""
    from config import get_current_model, get_current_model_index, get_model_count
    model = get_current_model()
    return jsonify({
        "name": model["name"],
        "display_name": model["display_name"],
        "type": model["type"],
        "vision": model["vision"],
        "index": get_current_model_index(),
        "total": get_model_count(),
    })


@app.route('/api/conversations')
def api_conversations():
    """API: 获取会话列表"""
    limit = request.args.get('limit', 50, type=int)
    conversations = store.get_all(limit=limit)
    return jsonify({
        "count": len(conversations),
        "conversations": conversations,
    })


@app.route('/api/conversations/<int:record_id>')
def api_conversation_detail(record_id):
    """API: 获取单条会话详情"""
    conv = store.get_by_id(record_id)
    if conv:
        return jsonify(conv)
    return jsonify({"error": "记录不存在"}), 404


@app.route('/api/clear', methods=['POST'])
def api_clear():
    """API: 清空历史"""
    store.clear()
    _event_queue.put({"event": "cleared"})
    return jsonify({"success": True, "message": "已清空"})


@app.route('/api/stream')
def api_stream():
    """
    SSE 实时推送端点
    当有新截图回复时，前端无需轮询即可立即收到通知
    """
    def event_stream():
        # 先发送当前最新 ID
        conversations = store.get_all(limit=1)
        latest_id = conversations[0]["id"] if conversations else 0
        yield f"data: {json.dumps({'event': 'init', 'latest_id': latest_id})}\n\n"

        while True:
            try:
                # 30秒超时，发送心跳保持连接
                event = _event_queue.get(timeout=30)
                yield f"data: {json.dumps(event)}\n\n"
            except queue.Empty:
                # 发送心跳
                yield f": heartbeat\n\n"

    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# ---- 截图文件服务 ----

@app.route('/screenshots/<path:filename>')
def serve_screenshot(filename):
    """提供截图文件访问"""
    return send_from_directory(SCREENSHOTS_DIR, filename)


def get_local_ip():
    """获取本机局域网 IP 地址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


def start_web_server():
    """启动 Web 服务器（在后台线程中运行）"""
    import threading

    local_ip = get_local_ip()

    print(f"\n{'='*50}")
    print(f"  Web 服务器已启动！")
    print(f"  本机访问: http://127.0.0.1:{WEB_PORT}")
    print(f"  手机访问: http://{local_ip}:{WEB_PORT}")
    print(f"  (新回复自动推送，无需手动刷新)")
    print(f"{'='*50}\n")

    server_thread = threading.Thread(
        target=lambda: app.run(
            host=WEB_HOST,
            port=WEB_PORT,
            debug=False,
            use_reloader=False,
            threaded=True,
        ),
        daemon=True,
    )
    server_thread.start()
    return server_thread
