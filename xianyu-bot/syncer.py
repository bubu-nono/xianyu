"""
闲鱼消息同步器

打开闲鱼消息页面，解析会话列表和聊天记录，
将新消息推送到 Java 后端。
"""
import time
import re
import logging
from datetime import datetime

from playwright.sync_api import Page

from config import MESSAGE_URL
from api_client import BackendClient

logger = logging.getLogger(__name__)


class MessageSyncer:
    """消息同步器"""

    def __init__(self, page: Page, backend: BackendClient):
        self.page = page
        self.backend = backend
        self._synced_msg_ids = set()

    def sync(self, account_id: int) -> int:
        """执行一次消息同步，返回新同步到的消息数量"""
        try:
            self.page.goto(MESSAGE_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(3)

            messages = self._extract_messages(account_id)
            if not messages:
                return 0

            new_messages = [m for m in messages if m["msg_id"] not in self._synced_msg_ids]
            if not new_messages:
                return 0

            success = self.backend.sync_messages(new_messages)
            if success:
                for m in new_messages:
                    self._synced_msg_ids.add(m["msg_id"])
                logger.info(f"同步完成: 新增 {len(new_messages)} 条消息")
                return len(new_messages)
            return 0
        except Exception as e:
            logger.error(f"消息同步失败: {e}")
            return 0

    def _extract_messages(self, account_id: int) -> list[dict]:
        """从当前页面提取消息列表"""
        messages = []

        # 尝试从会话列表提取
        items = self.page.query_selector_all(
            ".conversation-item, .msg-item, [class*=\"message\"], .chat-item, .list-item"
        )
        for item in items:
            try:
                msg = self._parse_item(item, account_id)
                if msg:
                    messages.append(msg)
            except Exception:
                continue

        if not messages:
            messages = self._try_generic_extract(account_id)

        return messages

    def _parse_item(self, item, account_id: int) -> dict | None:
        """从单个会话元素解析消息"""
        try:
            sender_el = item.query_selector(
                ".sender-name, .nickname, [class*=\"name\"], .username"
            )
            sender_name = sender_el.inner_text().strip() if sender_el else "未知"

            avatar_el = item.query_selector("img.avatar, img[class*=\"avatar\"]")
            avatar = avatar_el.get_attribute("src") if avatar_el else ""

            content_el = item.query_selector(
                ".content, .last-msg, [class*=\"content\"], .message-text"
            )
            content = content_el.inner_text().strip() if content_el else ""

            time_el = item.query_selector(".time, .msg-time, [class*=\"time\"]")
            time_text = time_el.inner_text().strip() if time_el else ""

            msg_id = item.get_attribute("data-msg-id") or item.get_attribute("data-id") or ""
            if not msg_id:
                msg_id = f"xy_{account_id}_{sender_name}_{int(time.time())}"

            sender_id = item.get_attribute("data-sender-id") or                         item.get_attribute("data-user-id") or                         f"user_{hash(sender_name) % 10000}"

            return {
                "account_id": account_id,
                "msg_id": msg_id,
                "sender_id": sender_id,
                "sender_name": sender_name,
                "sender_avatar": avatar,
                "msg_type": 1,
                "content": content,
                "direction": 0,
                "item_id": "",
                "item_title": "",
                "send_time": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.debug(f"解析会话项失败: {e}")
            return None

    def _try_generic_extract(self, account_id: int) -> list[dict]:
        """通用提取方式：兜底方案"""
        messages = []
        try:
            body_text = self.page.inner_text("body")
            lines = [l.strip() for l in body_text.split("\n") if l.strip()]

            for line in lines:
                m = re.match(r"^(.{2,30})[:：]\s*(.{1,200})$", line)
                if m:
                    messages.append({
                        "account_id": account_id,
                        "msg_id": f"gen_{account_id}_{hash(line)}",
                        "sender_id": f"user_{hash(m.group(1)) % 10000}",
                        "sender_name": m.group(1).strip(),
                        "sender_avatar": "",
                        "msg_type": 1,
                        "content": m.group(2).strip(),
                        "direction": 0,
                        "item_id": "",
                        "item_title": "",
                        "send_time": datetime.now().isoformat(),
                    })
        except Exception as e:
            logger.debug(f"通用提取失败: {e}")
        return messages

    def clear_synced_ids(self):
        self._synced_msg_ids.clear()
