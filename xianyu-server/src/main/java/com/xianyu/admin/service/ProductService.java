package com.xianyu.admin.service;

import com.xianyu.admin.entity.Product;
import com.xianyu.admin.repository.ProductRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.time.LocalDateTime;
import java.util.List;

@Service
public class ProductService {
    private static final Logger log = LoggerFactory.getLogger(ProductService.class);
    private final ProductRepository productRepository;
    public ProductService(ProductRepository productRepository) { this.productRepository = productRepository; }

    public List<Product> listAll() { return productRepository.findAll(); }
    public Product getById(Long id) { return productRepository.findById(id).orElseThrow(() -> new RuntimeException("商品不存在: " + id)); }

    @Transactional
    public Product create(Product product) {
        product.setStatus(3);
        Product saved = productRepository.save(product);
        log.info("创建商品: id={}, title={}", saved.getId(), saved.getTitle());
        return saved;
    }

    @Transactional
    public Product update(Long id, Product product) {
        Product exist = getById(id);
        exist.setTitle(product.getTitle()); exist.setDescription(product.getDescription());
        exist.setPrice(product.getPrice()); exist.setOriginalPrice(product.getOriginalPrice());
        exist.setCategory(product.getCategory()); exist.setImageUrls(product.getImageUrls());
        return productRepository.save(exist);
    }

    @Transactional
    public Product listProduct(Long id) {
        Product product = getById(id);
        product.setStatus(1); product.setListedAt(LocalDateTime.now());
        log.info("上架商品: id={}, title={}", id, product.getTitle());
        return productRepository.save(product);
    }

    @Transactional
    public Product delistProduct(Long id) {
        Product product = getById(id);
        product.setStatus(0);
        log.info("下架商品: id={}, title={}", id, product.getTitle());
        return productRepository.save(product);
    }

    @Transactional
    public void delete(Long id) { productRepository.deleteById(id); }
}