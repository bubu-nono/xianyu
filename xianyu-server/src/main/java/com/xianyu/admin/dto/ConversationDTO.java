package com.xianyu.admin.dto;

import java.time.LocalDateTime;

public class ConversationDTO {
    private String senderId;
    private String senderName;
    private String senderAvatar;
    private String lastMessage;
    private LocalDateTime lastMessageTime;
    private Integer unreadCount;
    private String itemTitle;

    public ConversationDTO() {}
    public ConversationDTO(String senderId, String senderName, String senderAvatar,
                          String lastMessage, LocalDateTime lastMessageTime,
                          Integer unreadCount, String itemTitle) {
        this.senderId = senderId; this.senderName = senderName;
        this.senderAvatar = senderAvatar; this.lastMessage = lastMessage;
        this.lastMessageTime = lastMessageTime; this.unreadCount = unreadCount;
        this.itemTitle = itemTitle;
    }

    public String getSenderId() { return senderId; }
    public void setSenderId(String senderId) { this.senderId = senderId; }
    public String getSenderName() { return senderName; }
    public void setSenderName(String senderName) { this.senderName = senderName; }
    public String getSenderAvatar() { return senderAvatar; }
    public void setSenderAvatar(String senderAvatar) { this.senderAvatar = senderAvatar; }
    public String getLastMessage() { return lastMessage; }
    public void setLastMessage(String lastMessage) { this.lastMessage = lastMessage; }
    public LocalDateTime getLastMessageTime() { return lastMessageTime; }
    public void setLastMessageTime(LocalDateTime lastMessageTime) { this.lastMessageTime = lastMessageTime; }
    public Integer getUnreadCount() { return unreadCount; }
    public void setUnreadCount(Integer unreadCount) { this.unreadCount = unreadCount; }
    public String getItemTitle() { return itemTitle; }
    public void setItemTitle(String itemTitle) { this.itemTitle = itemTitle; }
}