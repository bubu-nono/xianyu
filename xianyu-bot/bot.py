#!/usr/bin/env python3
"""
闲鱼多账号管理 Bot — Playwright 自动化入口

功能：
  1. 管理多个闲鱼账号的登录态
  2. 持久化浏览器 Context（下次启动免扫码）
  3. 定时心跳保活 + 会话检测
  4. 定期同步消息到 Java 后端

使用：
  python bot.py [--headless] [--account-dir ./storage]
"""
import os
import sys
import time
import json
import logging
import argparse
import signal
from pathlib import Path
from typing import Optional

from config import (
    BOT_DIR, STORAGE_DIR, HEARTBEAT_INTERVAL_SECONDS,
    MESSAGE_SYNC_INTERVAL_SECONDS, BROWSER_HEADLESS,
    BACKEND_BASE_URL,
)
from browser import BrowserManager
from login import LoginManager
from heartbeat import HeartbeatManager
from syncer import MessageSyncer
from api_client import BackendClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("bot")


class XianyuBot:
    """闲鱼 Bot 主控"""

    def __init__(self, headless: bool = BROWSER_HEADLESS):
        self.headless = headless
        self.browser = BrowserManager()
        self.backend = BackendClient()
        self.login_mgr: Optional[LoginManager] = None
        self.heartbeat_mgr: Optional[HeartbeatManager] = None
        self.syncer: Optional[MessageSyncer] = None

        # 账号配置：{ account_dir_name: { "local_id": int, "alias": str, "username": str } }
        self.accounts: dict = {}
        self._running = True
        self._current_account_id: Optional[int] = None

    # ---------------------------------------------------------------
    # 初始化
    # ---------------------------------------------------------------

    def load_accounts(self):
        """
        加载账号配置。
        检查 storage/ 下的子目录（每个目录对应一个账号），
        如果没有则提示用户添加。
        """
        storage_dirs = sorted([
            d for d in STORAGE_DIR.iterdir()
            if d.is_dir() and (d / "config.json").exists()
        ])

        if not storage_dirs:
            logger.info("未找到已配置的账号，进入添加流程")
            self._interactive_add_account()
            return self.load_accounts()

        for d in storage_dirs:
            with open(d / "config.json", "r", encoding="utf-8") as f:
                cfg = json.load(f)
            self.accounts[d.name] = cfg
            logger.info(f"加载账号: [{cfg.get('alias', d.name)}] {cfg.get('username', '')}")

    def _interactive_add_account(self):
        """交互式添加新账号"""
        print("\n=== 添加闲鱼账号 ===")
        alias = input("请输入账号别名（如 主号、小号A）: ").strip()
        username = input("请输入登录名（手机号/邮箱）: ").strip()
        if not alias or not username:
            logger.warning("别名和登录名不能为空")
            return

        dir_name = alias
        account_dir = STORAGE_DIR / dir_name
        account_dir.mkdir(parents=True, exist_ok=True)

        # 在后端注册
        result = self.backend.add_account(alias, username)
        local_id = result.get("id") if result else 0

        config = {
            "local_id": local_id,
            "alias": alias,
            "username": username,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(account_dir / "config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

        logger.info(f"账号 [{alias}] 添加成功")
        print(f"账号 [{alias}] 已添加，请运行 bot 完成首次登录\n")

    # ---------------------------------------------------------------
    # 账号登录
    # ---------------------------------------------------------------

    def login_account(self, account_name: str) -> bool:
        """执行单个账号的登录流程"""
        cfg = self.accounts[account_name]
        account_dir = STORAGE_DIR / account_name
        local_id = cfg.get("local_id", 0)

        logger.info(f"===== 登录账号 [{cfg['alias']}] =====")

        # 启动浏览器
        self.browser.start(headless=self.headless)

        # 初始化各管理器
        self.login_mgr = LoginManager(self.browser)
        self.heartbeat_mgr = HeartbeatManager(
            self.browser, self.login_mgr, account_dir,
            on_session_expired=lambda: self._on_session_expired(account_name),
        )

        # 尝试恢复会话
        restored = self.login_mgr.try_restore_session(account_dir)
        if not restored:
            logger.info("会话不存在或已过期，开始扫码登录...")
            ok = self.login_mgr.do_qrcode_login(account_dir)
            if not ok:
                logger.error(f"账号 [{cfg['alias']}] 登录失败")
                self.browser.stop()
                return False

        # 更新后端状态
        self.backend.update_account_status(local_id, 1)
        self._current_account_id = local_id

        # 初始化 syncer
        self.syncer = MessageSyncer(self.browser.page, self.backend)

        logger.info(f"账号 [{cfg['alias']}] 登录成功!")
        return True

    def _on_session_expired(self, account_name: str):
        """会话过期回调"""
        cfg = self.accounts[account_name]
        logger.warning(f"账号 [{cfg['alias']}] 会话已过期")
        self.backend.update_account_status(cfg["local_id"], 2)
        self._running = False

    # ---------------------------------------------------------------
    # 主循环
    # ---------------------------------------------------------------

    def run_forever(self):
        """主循环：心跳 + 消息同步"""
        if not self.syncer:
            logger.error("syncer 未初始化")
            return

        logger.info("Bot 开始运行（心跳 + 消息同步）")
        logger.info(f"  心跳间隔: {HEARTBEAT_INTERVAL_SECONDS}s")
        logger.info(f"  消息同步间隔: {MESSAGE_SYNC_INTERVAL_SECONDS}s")
        logger.info("按 Ctrl+C 停止")

        heartbeat_cycle = 0

        while self._running:
            try:
                cycle_start = time.time()
                heartbeat_cycle += 1

                # ----- 心跳 -----
                alive = self.heartbeat_mgr.heartbeat()
                if alive and self._current_account_id:
                    self.backend.heartbeat(self._current_account_id)

                # ----- 消息同步（每轮都做） -----
                if alive and self.syncer:
                    new_count = self.syncer.sync(self._current_account_id)
                    if new_count > 0:
                        logger.info(f"本轮同步到 {new_count} 条新消息")

                # ----- 等待到下一个周期 -----
                elapsed = time.time() - cycle_start
                sleep_time = max(1, HEARTBEAT_INTERVAL_SECONDS - elapsed)
                self._sleep_with_interrupt(sleep_time)

            except KeyboardInterrupt:
                logger.info("收到 Ctrl+C，正在停止...")
                break
            except Exception as e:
                logger.error(f"主循环异常: {e}", exc_info=True)
                self._sleep_with_interrupt(10)

        self._cleanup()

    def _sleep_with_interrupt(self, seconds: float):
        """可中断的休眠"""
        for _ in range(int(seconds)):
            if not self._running:
                break
            time.sleep(1)

    def _cleanup(self):
        """清理资源"""
        logger.info("清理资源...")
        if self._current_account_id:
            self.backend.update_account_status(self._current_account_id, 0)
        self.browser.stop()
        self.backend.close()
        logger.info("Bot 已停止")

    def stop(self):
        """安全停止"""
        self._running = False


# ---------------------------------------------------------------
# CLI 入口
# ---------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="闲鱼多账号 Bot")
    parser.add_argument(
        "--headless", action="store_true",
        help="无头模式（首次登录不推荐使用，因为需要扫码）"
    )
    parser.add_argument(
        "--add", action="store_true",
        help="添加新账号"
    )
    args = parser.parse_args()

    bot = XianyuBot(headless=args.headless)

    if args.add:
        bot._interactive_add_account()
        return

    # 正常启动
    bot.load_accounts()
    if not bot.accounts:
        logger.error("没有配置账号，请先使用 --add 添加")
        sys.exit(1)

    # 目前只管理第一个账号（后续支持多账号轮询）
    account_name = list(bot.accounts.keys())[0]
    ok = bot.login_account(account_name)
    if not ok:
        sys.exit(1)

    # 注册信号处理
    signal.signal(signal.SIGINT, lambda s, f: bot.stop())
    signal.signal(signal.SIGTERM, lambda s, f: bot.stop())

    bot.run_forever()


if __name__ == "__main__":
    main()
