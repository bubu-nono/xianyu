package com.xianyu.admin.entity;

import javax.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "xy_message")
public class Message {

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(name = "account_id", nullable = false)
    private Long accountId;
    @Column(name = "msg_id", length = 128, unique = true)
    private String msgId;
    @Column(name = "sender_id", length = 64)
    private String senderId;
    @Column(name = "sender_name", length = 64)
    private String senderName;
    @Column(name = "sender_avatar", length = 512)
    private String senderAvatar;
    @Column(name = "msg_type")
    private Integer msgType;
    @Column(length = 4000)
    private String content;
    @Column(name = "direction")
    private Integer direction;
    @Column(name = "is_read")
    private Boolean read;
    @Column(name = "item_id", length = 64)
    private String itemId;
    @Column(name = "item_title", length = 128)
    private String itemTitle;
    @Column(name = "send_time")
    private LocalDateTime sendTime;
    @Column(name = "received_at", updatable = false)
    private LocalDateTime receivedAt;

    @PrePersist
    protected void onCreate() {
        receivedAt = LocalDateTime.now();
        if (read == null) read = false;
        if (direction == null) direction = 0;
    }

    public Message() {}
    public Message(Long id, Long accountId, String msgId, String senderId, String senderName,
                   String senderAvatar, Integer msgType, String content, Integer direction,
                   Boolean read, String itemId, String itemTitle, LocalDateTime sendTime,
                   LocalDateTime receivedAt) {
        this.id = id; this.accountId = accountId; this.msgId = msgId;
        this.senderId = senderId; this.senderName = senderName; this.senderAvatar = senderAvatar;
        this.msgType = msgType; this.content = content; this.direction = direction;
        this.read = read; this.itemId = itemId; this.itemTitle = itemTitle;
        this.sendTime = sendTime; this.receivedAt = receivedAt;
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public Long getAccountId() { return accountId; }
    public void setAccountId(Long accountId) { this.accountId = accountId; }
    public String getMsgId() { return msgId; }
    public void setMsgId(String msgId) { this.msgId = msgId; }
    public String getSenderId() { return senderId; }
    public void setSenderId(String senderId) { this.senderId = senderId; }
    public String getSenderName() { return senderName; }
    public void setSenderName(String senderName) { this.senderName = senderName; }
    public String getSenderAvatar() { return senderAvatar; }
    public void setSenderAvatar(String senderAvatar) { this.senderAvatar = senderAvatar; }
    public Integer getMsgType() { return msgType; }
    public void setMsgType(Integer msgType) { this.msgType = msgType; }
    public String getContent() { return content; }
    public void setContent(String content) { this.content = content; }
    public Integer getDirection() { return direction; }
    public void setDirection(Integer direction) { this.direction = direction; }
    public Boolean getRead() { return read; }
    public void setRead(Boolean read) { this.read = read; }
    public String getItemId() { return itemId; }
    public void setItemId(String itemId) { this.itemId = itemId; }
    public String getItemTitle() { return itemTitle; }
    public void setItemTitle(String itemTitle) { this.itemTitle = itemTitle; }
    public LocalDateTime getSendTime() { return sendTime; }
    public void setSendTime(LocalDateTime sendTime) { this.sendTime = sendTime; }
    public LocalDateTime getReceivedAt() { return receivedAt; }
    public void setReceivedAt(LocalDateTime receivedAt) { this.receivedAt = receivedAt; }
}