"""
Playwright 浏览器管理 + Context 持久化

管理 Playwright 浏览器实例和上下文持久化。
每次登录成功后持久化 Cookie + localStorage 到本地文件，
下次启动时自动加载以维持登录态。
"""
import json
import time
import logging
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page

from config import STORAGE_DIR, BROWSER_HEADLESS, BROWSER_VIEWPORT, XIANYU_BASE_URL

logger = logging.getLogger(__name__)


class BrowserManager:
    """浏览器管理器，负责 Context 的创建、持久化和恢复"""

    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    def start(self, headless: bool = BROWSER_HEADLESS):
        """启动 Playwright 并创建 Chromium 浏览器实例"""
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        logger.info(f"浏览器启动完成, headless={headless}")

    def stop(self):
        """关闭浏览器并释放资源"""
        if self._context:
            try:
                self._context.close()
            except Exception:
                pass
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
        logger.info("浏览器已关闭")

    @property
    def context(self) -> Optional[BrowserContext]:
        return self._context

    @property
    def page(self) -> Optional[Page]:
        return self._page

    def create_context(self, storage_path: Optional[Path] = None) -> BrowserContext:
        """创建浏览器上下文，支持从文件恢复 Cookie + localStorage"""
        context_opts = {
            "viewport": BROWSER_VIEWPORT,
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
        }

        self._context = self._browser.new_context(**context_opts)
        self._page = self._context.new_page()

        if storage_path and storage_path.exists():
            self._load_storage(storage_path)

        return self._context

    def save_storage(self, storage_path: Path):
        """持久化当前 Context 的 Cookie + localStorage 到文件"""
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._context:
            logger.warning("Context 为空，跳过持久化")
            return

        cookies = self._context.cookies()
        local_storage = {}
        try:
            ls_json = self._page.evaluate("() => JSON.stringify(window.localStorage)")
            local_storage = json.loads(ls_json) if ls_json else {}
        except Exception:
            local_storage = {}

        storage_data = {"cookies": cookies, "localStorage": local_storage, "origin": XIANYU_BASE_URL}
        with open(storage_path, "w", encoding="utf-8") as f:
            json.dump(storage_data, f, ensure_ascii=False, indent=2)
        logger.info(f"Context 已持久化到: {storage_path} (cookies: {len(cookies)})")

    def _load_storage(self, storage_path: Path):
        """从文件恢复 Cookie + localStorage"""
        with open(storage_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        cookies = data.get("cookies", [])
        if cookies and self._context:
            self._context.add_cookies(cookies)
            logger.info(f"已恢复 {len(cookies)} 条 Cookie")

        ls = data.get("localStorage", {})
        if ls and self._page:
            try:
                for key, value in ls.items():
                    safe_key = key.replace("'", "\\'")
                    safe_val = value.replace("'", "\\'")
                    self._page.evaluate(f"window.localStorage.setItem('{safe_key}', '{safe_val}')")
                logger.info(f"已恢复 {len(ls)} 条 localStorage")
            except Exception as e:
                logger.warning(f"恢复 localStorage 失败: {e}")

    def navigate(self, url: str) -> Page:
        """导航到指定 URL"""
        if not self._page:
            raise RuntimeError("浏览器未启动，请先调用 start()")
        self._page.goto(url, wait_until="networkidle", timeout=60000)
        return self._page

    def screenshot(self, path: str):
        """截图，方便调试"""
        if self._page:
            self._page.screenshot(path=path, full_page=True)
