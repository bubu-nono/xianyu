"""
闲鱼 Bot 配置文件
"""
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

# 项目根目录
BOT_DIR = Path(__file__).parent

# 浏览器上下文持久化目录
STORAGE_DIR = BOT_DIR / "storage"
STORAGE_DIR.mkdir(exist_ok=True)

# 二维码保存路径
QR_CODE_PATH = BOT_DIR / "qrcode.png"

# ============================================================
# 闲鱼平台配置
# ============================================================
# 闲鱼 Web 端域名（目前为 goofish.com）
XIANYU_BASE_URL = "https://www.goofish.com"
# 闲鱼登录页（淘宝统一登录）
LOGIN_URL = "https://login.taobao.com/"
# 闲鱼消息页面（卖家消息中心）
MESSAGE_URL = "https://www.goofish.com/message"
# 闲鱼我发布的商品页
MY_PRODUCTS_URL = "https://www.goofish.com/my/products"

# ============================================================
# Java 后端配置
# ============================================================
BACKEND_BASE_URL = "http://localhost:8080"
BOT_API_KEY = "xianyu-bot-2024"  # 简单鉴权，生产环境应使用更安全的密钥

# ============================================================
# 定时任务间隔
# ============================================================
HEARTBEAT_INTERVAL_SECONDS = 60     # 心跳保活间隔
MESSAGE_SYNC_INTERVAL_SECONDS = 30  # 消息拉取间隔
SESSION_CHECK_INTERVAL_SECONDS = 300  # 会话有效性检查（5分钟一次完整检查）

# ============================================================
# 浏览器配置
# ============================================================
BROWSER_HEADLESS = False  # 首次登录需要扫码，设为 False 可见浏览器窗口
BROWSER_USER_DATA_DIR = None  # 可指定 Chrome 用户数据目录，None 使用 Playwright 默认
BROWSER_VIEWPORT = {"width": 1366, "height": 768}
