package com.xianyu.admin.entity;

import javax.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "xy_product")
public class Product {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false, length = 128)
    private String title;
    @Column(length = 4000)
    private String description;
    @Column(nullable = false)
    private BigDecimal price;
    @Column(name = "original_price")
    private BigDecimal originalPrice;
    @Column(length = 64)
    private String category;
    @Column(name = "image_urls", length = 2000)
    private String imageUrls;
    @Column(nullable = false)
    private Integer status;
    @Column(name = "account_id")
    private Long accountId;
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;
    @Column(name = "updated_at")
    private LocalDateTime updatedAt;
    @Column(name = "listed_at")
    private LocalDateTime listedAt;

    @PrePersist
    protected void onCreate() { createdAt = LocalDateTime.now(); updatedAt = LocalDateTime.now(); if (status == null) status = 0; }
    @PreUpdate
    protected void onUpdate() { updatedAt = LocalDateTime.now(); }

    public Product() {}
    // getters & setters
    public Long getId() { return id; } public void setId(Long id) { this.id = id; }
    public String getTitle() { return title; } public void setTitle(String title) { this.title = title; }
    public String getDescription() { return description; } public void setDescription(String description) { this.description = description; }
    public BigDecimal getPrice() { return price; } public void setPrice(BigDecimal price) { this.price = price; }
    public BigDecimal getOriginalPrice() { return originalPrice; } public void setOriginalPrice(BigDecimal originalPrice) { this.originalPrice = originalPrice; }
    public String getCategory() { return category; } public void setCategory(String category) { this.category = category; }
    public String getImageUrls() { return imageUrls; } public void setImageUrls(String imageUrls) { this.imageUrls = imageUrls; }
    public Integer getStatus() { return status; } public void setStatus(Integer status) { this.status = status; }
    public Long getAccountId() { return accountId; } public void setAccountId(Long accountId) { this.accountId = accountId; }
    public LocalDateTime getCreatedAt() { return createdAt; } public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
    public LocalDateTime getUpdatedAt() { return updatedAt; } public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }
    public LocalDateTime getListedAt() { return listedAt; } public void setListedAt(LocalDateTime listedAt) { this.listedAt = listedAt; }
}