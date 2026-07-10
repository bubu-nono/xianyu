package com.xianyu.admin.repository;

import com.xianyu.admin.entity.Product;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface ProductRepository extends JpaRepository<Product, Long> {
    List<Product> findByAccountId(Long accountId);
    List<Product> findByAccountIdAndStatus(Long accountId, Integer status);
}
