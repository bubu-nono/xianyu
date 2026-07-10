"""
心跳保活 + 会话有效性检测

定期检测登录状态是否有效，通过访问闲鱼页面检查 Cookie 是否过期。
如果发现会话过期，触发重新登录流程。
"""
import time
import logging
from pathlib import Path
from typing import Optional, Callable

from playwright.sync_api import Page

from config import HEARTBEAT_INTERVAL_SECONDS, SESSION_CHECK_INTERVAL_SECONDS
from browser import BrowserManager
from login import LoginManager

logger = logging.getLogger(__name__)

# 会话有效性检查间隔（内部计数，每 N 次心跳做一次完整检查）
_CHECK_EVERY_N_HEARTBEATS = max(1, SESSION_CHECK_INTERVAL_SECONDS // HEARTBEAT_INTERVAL_SECONDS)


class HeartbeatManager:
    """心跳管理器"""

    def __init__(self, browser_mgr: BrowserManager, login_mgr: LoginManager,
                 account_dir: Path, on_session_expired: Optional[Callable] = None):
        self.browser = browser_mgr
        self.login = login_mgr
        self.account_dir = account_dir
        self.on_session_expired = on_session_expired
        self._heartbeat_count = 0

    def heartbeat(self) -> bool:
        """
        执行一次心跳。
        返回 True 表示会话正常，False 表示需要处理（调用方重试或登出）。
        """
        self._heartbeat_count += 1
        do_full_check = (self._heartbeat_count % _CHECK_EVERY_N_HEARTBEATS == 0)

        try:
            page = self.browser.page
            if not page or page.is_closed():
                logger.warning("页面已关闭，心跳跳过")
                return False

            if do_full_check:
                return self._full_check(page)
            else:
                return self._light_check(page)

        except Exception as e:
            logger.error(f"心跳异常: {e}")
            return False

    def _light_check(self, page: Page) -> bool:
        """轻量检查：执行简单 JS 确认页面未崩溃"""
        try:
            ready = page.evaluate("() => document.readyState === 'complete'")
            return bool(ready)
        except Exception:
            return False

    def _full_check(self, page: Page) -> bool:
        """完整检查：导航到首页检测登录状态"""
        logger.info("执行会话有效性检查...")
        try:
            page.goto("https://www.goofish.com", wait_until="domcontentloaded", timeout=30000)
            time.sleep(2)

            if self.login._is_logged_in(page):
                logger.info("会话有效")
                return True
            else:
                logger.warning("会话已过期！")
                if self.on_session_expired:
                    self.on_session_expired()
                return False
        except Exception as e:
            logger.error(f"会话检查失败: {e}")
            return False

    def fast_check(self) -> bool:
        """快速检查（不导航，仅看 Cookie）"""
        try:
            page = self.browser.page
            if not page or page.is_closed():
                return False
            cookies = page.context.cookies()
            for c in cookies:
                if "sid" in c.get("name", "").lower():
                    expires = c.get("expires", 0)
                    if expires > 0 and expires < time.time():
                        return False
            return True
        except Exception:
            return False
