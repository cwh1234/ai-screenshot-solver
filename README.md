# 📸 DeepSeek 截图助手

自动截图并发送到 DeepSeek AI 进行分析，支持电脑端截图和手机端查看回复。

## 功能

| 功能 | 操作方式 | 说明 |
|------|---------|------|
| 全屏截图 | `Ctrl+Alt` 或 `Shift+A` | 截取全部屏幕，自动发送到 DeepSeek |
| 区域截图 | 鼠标左键长按3秒 | 第一次长按=起点，第二次长按=终点，自动发送 |
| AI 回复 | 自动 | 使用 DeepSeek-v4-pro 模型分析图片 |
| 手机查看 | 浏览器打开 `http://电脑IP:5000` | 同一网络下手机可查看所有回复 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行程序

```bash
python main.py
```

> ⚠ **Windows 用户注意**：全局热键功能需要**管理员权限**。程序会自动请求权限提升。

### 3. 手机查看回复

确保手机和电脑在同一 Wi-Fi 网络下：
1. 启动程序后会显示访问地址（如 `http://192.168.1.100:5000`）
2. 手机浏览器打开该地址即可查看所有截图和 DeepSeek 的回复

## 打包为 EXE

```bash
build_exe.bat
```

生成的文件在 `dist/DeepSeek截图助手.exe`。

## 配置

编辑 `config.py` 可修改：

- **API Key**: DeepSeek API 密钥
- **模型**: DeepSeek 模型名称
- **提示词**: 发送给 AI 的默认提示词
- **端口**: Web 服务器端口（默认 5000）
- **长按秒数**: 区域截图的长按时间（默认 3 秒）

## 项目结构

```
offer_copy/
├── main.py                  # 主入口
├── config.py                # 配置文件
├── screenshot_manager.py    # 截图管理
├── hotkey_manager.py        # 热键监听
├── deepseek_client.py       # DeepSeek API 客户端
├── conversation_store.py    # 会话存储
├── web_server.py            # Web 服务器
├── templates/
│   └── index.html           # 手机端网页
├── screenshots/             # 截图保存目录（自动创建）
├── requirements.txt         # Python 依赖
├── build_exe.bat            # EXE 打包脚本
└── README.md                # 本文件
```
