"""
数据模型定义
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
from enum import Enum


class AccountStatus(Enum):
    """闲鱼账号在线状态"""
    OFFLINE = 0
    ONLINE = 1
    SESSION_EXPIRED = 2
    BANNED = 3


class MessageDirection(Enum):
    """消息方向"""
    RECEIVED = 0   # 收到的消息（买家发来的）
    SENT = 1       # 发出的回复


class MessageType(Enum):
    """消息类型"""
    BUYER_INQUIRY = 1   # 买家咨询
    SYSTEM_NOTICE = 2   # 系统通知
    TRADE_REMINDER = 3  # 交易提醒
    BARGAIN = 4         # 议价


@dataclass
class AccountInfo:
    """闲鱼账号信息"""
    username: str                        # 登录名（手机号/邮箱）
    alias: str = ""                      # 本地别名（如 "主号"）
    nickname: str = ""                   # 闲鱼昵称
    user_id: str = ""                    # 闲鱼用户 ID
    avatar_url: str = ""                 # 头像 URL
    status: AccountStatus = AccountStatus.OFFLINE


@dataclass
class BotAccount:
    """Bot 管理的账号（含持久化上下文路径）"""
    account: AccountInfo
    context_dir: str = ""                # Playwright context 持久化目录
    cookie_file: str = ""                # Cookie 文件路径
    last_heartbeat: Optional[datetime] = None
    is_logged_in: bool = False


@dataclass
class SyncMessage:
    """从闲鱼同步的消息"""
    account_id: int                      # 关联的本地账号 ID（后端定义）
    msg_id: str                          # 闲鱼平台消息 ID（去重）
    sender_id: str                       # 发送者 ID
    sender_name: str                     # 发送者昵称
    sender_avatar: str = ""              # 发送者头像
    msg_type: int = 1                    # 消息类型：1-买家咨询
    content: str = ""                    # 消息内容
    direction: int = 0                   # 方向：0-收到 1-发出
    item_id: str = ""                    # 关联商品 ID
    item_title: str = ""                 # 关联商品标题
    send_time: Optional[str] = None      # 消息发送时间（ISO 格式）
