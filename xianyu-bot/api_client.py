"""
Java 后端 API 客户端

通过 HTTP 将同步到的消息、账号状态推送到 Spring Boot 后端。
"""
import logging
from typing import Optional, Any

import httpx

from config import BACKEND_BASE_URL, BOT_API_KEY

logger = logging.getLogger(__name__)


class BackendClient:
    """与 Java 后端通信的客户端"""

    def __init__(self, base_url: str = BACKEND_BASE_URL, api_key: str = BOT_API_KEY):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=30.0,
            headers={
                "Content-Type": "application/json",
                "X-Bot-Api-Key": api_key,
            },
        )

    def add_account(self, alias: str, username: str, nickname: str = "") -> Optional[dict]:
        """在后台注册一个新账号"""
        try:
            resp = self.client.post("/api/bot/accounts", json={
                "alias": alias, "username": username, "nickname": nickname,
            })
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"添加账号失败: {e}")
            return None

    def update_account_status(self, account_id: int, status: int, nickname: str = "",
                               avatar_url: str = "") -> bool:
        """更新账号在线状态"""
        try:
            payload: dict[str, Any] = {"status": status}
            if nickname:
                payload["nickname"] = nickname
            if avatar_url:
                payload["avatar_url"] = avatar_url
            resp = self.client.post(f"/api/bot/accounts/{account_id}/status", json=payload)
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"更新账号状态失败 (id={account_id}): {e}")
            return False

    def list_accounts(self) -> list:
        """获取后端所有已注册账号"""
        try:
            resp = self.client.get("/api/account/list")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"获取账号列表失败: {e}")
            return []

    def sync_messages(self, messages: list[dict]) -> bool:
        """批量推送同步到的消息到后端"""
        try:
            resp = self.client.post("/api/bot/messages/sync", json={"messages": messages})
            resp.raise_for_status()
            data = resp.json()
            logger.info(f"消息同步完成: 推送 {len(messages)} 条, 新增 {data.get('saved', 0)} 条")
            return True
        except Exception as e:
            logger.error(f"消息同步失败: {e}")
            return False

    def heartbeat(self, account_id: int) -> bool:
        """发送心跳，告知后端 Bot 仍在运行"""
        try:
            resp = self.client.post(f"/api/bot/accounts/{account_id}/heartbeat")
            resp.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"心跳失败 (account_id={account_id}): {e}")
            return False

    def close(self):
        self.client.close()
