"""
闲鱼登录流程

支持两种登录方式：
1. Cookie 恢复（自动）—— 从持久化文件加载已有会话
2. 扫码登录（手动）—— 打开浏览器，展示二维码，等待用户扫码
"""
import json
import time
import logging
from pathlib import Path
from typing import Optional

from playwright.sync_api import Page, expect

from config import STORAGE_DIR, QR_CODE_PATH, XIANYU_BASE_URL, LOGIN_URL
from models import AccountInfo, AccountStatus
from browser import BrowserManager

logger = logging.getLogger(__name__)


# 检测是否已登录的选择器（闲鱼首页登录后可见的元素）
LOGGED_IN_INDICATORS = [
    ".user-info",
    ".avatar",
    ".my-zone",
    '[data-testid="my"]',
    'a[href*="my"]',
]

# 登录二维码选择器
QR_CODE_SELECTORS = [
    "#login_qrcode img",
    ".qrcode-img img",
    "#J_QRCodeImg",
    "img.qrcode",
]


class LoginManager:
    """登录管理器"""

    def __init__(self, browser_mgr: BrowserManager):
        self.browser = browser_mgr

    # ---------------------------------------------------------------
    # 会话恢复（自动）
    # ---------------------------------------------------------------

    def try_restore_session(self, account_dir: Path) -> bool:
        """
        尝试从持久化文件恢复会话。
        返回 True 表示会话有效（已登录），False 表示需要重新登录。
        """
        storage_file = account_dir / "storage.json"
        if not storage_file.exists():
            logger.info(f"未找到持久化文件: {storage_file}，需要首次登录")
            return False

        # 创建 Context 并加载存储
        self.browser.create_context(storage_path=storage_file)
        page = self.browser.navigate(XIANYU_BASE_URL)
        self._restore_local_storage(page, storage_file)

        # 检测是否登录有效
        time.sleep(3)
        if self._is_logged_in(page):
            logger.info("会话恢复成功，已登录")
            return True
        else:
            logger.warning("会话已过期，需要重新登录")
            return False

    # ---------------------------------------------------------------
    # 扫码登录
    # ---------------------------------------------------------------

    def do_qrcode_login(self, account_dir: Path, timeout_minutes: int = 3) -> bool:
        """
        执行扫码登录流程：
        1. 打开登录页面
        2. 等待二维码出现并截图保存
        3. 等待用户扫码（轮询检测登录状态）
        4. 登录成功后持久化会话
        """
        page = self.browser.navigate(LOGIN_URL)
        time.sleep(3)

        # 等待二维码出现
        qr_element = self._wait_for_qrcode(page)
        if not qr_element:
            logger.error("未找到二维码元素，登录页面可能已变更")
            return False

        # 截图二维码保存到本地
        qr_element.screenshot(path=str(QR_CODE_PATH))
        logger.info(f"二维码已保存到: {QR_CODE_PATH}")
        print(f"\n⚠️  请在浏览器窗口中扫码登录，或打开 {QR_CODE_PATH} 扫码")
        print(f"⏳  等待扫码中（最长 {timeout_minutes} 分钟）...\n")

        # 轮询等待登录成功
        deadline = time.time() + timeout_minutes * 60
        logged_in = False
        while time.time() < deadline:
            time.sleep(2)
            if self._is_logged_in(page):
                logged_in = True
                break
            # 检查页面是否已跳转到闲鱼首页
            if XIANYU_BASE_URL.rstrip("/") in page.url.rstrip("/"):
                if self._is_logged_in(page):
                    logged_in = True
                    break

        if not logged_in:
            logger.error("扫码登录超时")
            return False

        logger.info("扫码登录成功！")
        # 持久化会话
        self.browser.save_storage(account_dir / "storage.json")
        return True

    # ---------------------------------------------------------------
    # 工具方法
    # ---------------------------------------------------------------

    def _is_logged_in(self, page: Page) -> bool:
        """检测当前页面是否已登录"""
        try:
            # 方法 1: 检测页面元素
            for selector in LOGGED_IN_INDICATORS:
                try:
                    el = page.query_selector(selector)
                    if el:
                        return True
                except Exception:
                    continue

            # 方法 2: 检测 Cookie（存在且未过期）
            cookies = page.context.cookies()
            for c in cookies:
                if "sid" in c.get("name", "").lower() or "session" in c.get("name", "").lower():
                    if c.get("expires", 0) == -1 or c.get("expires", 0) > time.time():
                        return True

            # 方法 3: 检测 URL 是否已从 login 跳转
            current_url = page.url.lower()
            if "login" not in current_url and "passport" not in current_url:
                # 不在登录页也不能保证已登录，保守起见结合 Cookie 判断
                pass

            return False
        except Exception as e:
            logger.debug(f"检测登录状态失败: {e}")
            return False

    def _wait_for_qrcode(self, page: Page, timeout: int = 15) -> Optional[object]:
        """等待二维码元素加载"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            for selector in QR_CODE_SELECTORS:
                try:
                    el = page.query_selector(selector)
                    if el and el.is_visible():
                        return el
                except Exception:
                    continue
            time.sleep(1)
        return None

    def _restore_local_storage(self, page: Page, storage_file: Path):
        """恢复 localStorage（需要在对应域名下执行）"""
        try:
            with open(storage_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            ls = data.get("localStorage", {})
            if ls:
                for key, value in ls.items():
                    page.evaluate(
                        f"window.localStorage.setItem('{key}', '{value}')"
                    )
                logger.info(f"已恢复 {len(ls)} 条 localStorage")
        except Exception as e:
            logger.warning(f"恢复 localStorage 失败: {e}")

    def get_account_info(self, page: Page) -> Optional[AccountInfo]:
        """从页面获取已登录账号的信息"""
        try:
            # 尝试从页面提取用户信息
            nickname = ""
            avatar = ""
            user_id = ""

            # 昵称 —— 需要根据闲鱼实际 DOM 结构调整选择器
            for sel in ['.nickname', '.user-name', '.username', '[data-field="nick"]']:
                el = page.query_selector(sel)
                if el:
                    nickname = el.inner_text().strip()
                    break

            # 头像
            for sel in ['img.avatar', '.user-avatar img', '[data-field="avatar"] img']:
                el = page.query_selector(sel)
                if el:
                    avatar = el.get_attribute("src") or ""
                    break

            # 可从页面 URL 或 JS 变量提取 user_id

            return AccountInfo(
                username="",
                nickname=nickname,
                user_id=user_id,
                avatar_url=avatar,
                status=AccountStatus.ONLINE,
            )
        except Exception as e:
            logger.error(f"获取账号信息失败: {e}")
            return None
