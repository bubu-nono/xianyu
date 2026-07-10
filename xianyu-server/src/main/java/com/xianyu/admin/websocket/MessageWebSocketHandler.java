package com.xianyu.admin.websocket;

import com.xianyu.admin.entity.Message;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

@Component
public class MessageWebSocketHandler {
    private static final Logger log = LoggerFactory.getLogger(MessageWebSocketHandler.class);

    public void broadcastNewMessage(Message message) {
        log.debug("WebSocket disabled, message id={} not broadcasted", message.getId());
    }

    public void broadcastUnreadUpdate(Long accountId, Integer unreadCount) {
        log.debug("WebSocket disabled, unread update for account={} not broadcasted", accountId);
    }
}