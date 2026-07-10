package com.xianyu.admin.entity;

import javax.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "xy_account")
public class Account {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 64)
    private String alias;

    @Column(nullable = false, length = 64)
    private String username;

    @Column(name = "auth_cookie", length = 4000)
    private String authCookie;

    @Column(name = "auth_token", length = 1024)
    private String authToken;

    @Column(nullable = false)
    private Integer status;

    @Column(name = "is_active")
    private Boolean active;

    @Column(name = "avatar_url", length = 512)
    private String avatarUrl;

    @Column(length = 64)
    private String nickname;

    @Column(name = "unread_count")
    private Integer unreadCount;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at")
    private LocalDateTime updatedAt;

    @Column(name = "last_sync_time")
    private LocalDateTime lastSyncTime;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        updatedAt = LocalDateTime.now();
        if (status == null) status = 0;
        if (unreadCount == null) unreadCount = 0;
        if (active == null) active = false;
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = LocalDateTime.now();
    }

    public Account() {}

    public Account(Long id, String alias, String username, String authCookie, String authToken,
                   Integer status, Boolean active, String avatarUrl, String nickname,
                   Integer unreadCount, LocalDateTime createdAt, LocalDateTime updatedAt,
                   LocalDateTime lastSyncTime) {
        this.id = id; this.alias = alias; this.username = username;
        this.authCookie = authCookie; this.authToken = authToken;
        this.status = status; this.active = active; this.avatarUrl = avatarUrl;
        this.nickname = nickname; this.unreadCount = unreadCount;
        this.createdAt = createdAt; this.updatedAt = updatedAt;
        this.lastSyncTime = lastSyncTime;
    }

    // Getters and Setters
    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getAlias() { return alias; }
    public void setAlias(String alias) { this.alias = alias; }
    public String getUsername() { return username; }
    public void setUsername(String username) { this.username = username; }
    public String getAuthCookie() { return authCookie; }
    public void setAuthCookie(String authCookie) { this.authCookie = authCookie; }
    public String getAuthToken() { return authToken; }
    public void setAuthToken(String authToken) { this.authToken = authToken; }
    public Integer getStatus() { return status; }
    public void setStatus(Integer status) { this.status = status; }
    public Boolean getActive() { return active; }
    public void setActive(Boolean active) { this.active = active; }
    public String getAvatarUrl() { return avatarUrl; }
    public void setAvatarUrl(String avatarUrl) { this.avatarUrl = avatarUrl; }
    public String getNickname() { return nickname; }
    public void setNickname(String nickname) { this.nickname = nickname; }
    public Integer getUnreadCount() { return unreadCount; }
    public void setUnreadCount(Integer unreadCount) { this.unreadCount = unreadCount; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
    public LocalDateTime getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }
    public LocalDateTime getLastSyncTime() { return lastSyncTime; }
    public void setLastSyncTime(LocalDateTime lastSyncTime) { this.lastSyncTime = lastSyncTime; }
}
