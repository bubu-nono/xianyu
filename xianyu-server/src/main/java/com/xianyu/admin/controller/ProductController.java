package com.xianyu.admin.controller;

import com.xianyu.admin.entity.Product;
import com.xianyu.admin.service.ProductService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/product")
@CrossOrigin(origins = "*")
public class ProductController {
    private final ProductService productService;
    public ProductController(ProductService productService) { this.productService = productService; }

    @GetMapping("/list")
    public ResponseEntity<List<Product>> listAll() { return ResponseEntity.ok(productService.listAll()); }

    @GetMapping("/{id}")
    public ResponseEntity<Product> getById(@PathVariable Long id) { return ResponseEntity.ok(productService.getById(id)); }

    @PostMapping("/create")
    public ResponseEntity<Product> create(@RequestBody Product product) { return ResponseEntity.ok(productService.create(product)); }

    @PostMapping("/update/{id}")
    public ResponseEntity<Product> update(@PathVariable Long id, @RequestBody Product product) {
        return ResponseEntity.ok(productService.update(id, product));
    }

    @PostMapping("/list/{id}")
    public ResponseEntity<Product> listProduct(@PathVariable Long id) { return ResponseEntity.ok(productService.listProduct(id)); }

    @PostMapping("/delist/{id}")
    public ResponseEntity<Product> delistProduct(@PathVariable Long id) { return ResponseEntity.ok(productService.delistProduct(id)); }

    @PostMapping("/delete/{id}")
    public ResponseEntity<?> delete(@PathVariable Long id) { productService.delete(id); return ResponseEntity.ok(java.util.Map.of("success", true)); }
}