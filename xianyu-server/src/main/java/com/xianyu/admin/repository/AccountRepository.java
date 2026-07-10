package com.xianyu.admin.repository;

import com.xianyu.admin.entity.Account;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 闲鱼账号数据访问层
 * <p>
 * 提供账号的增删改查及状态查询方法。
 * </p>
 *
 * @author xianyu-admin
 * @version 1.0.0
 */
@Repository
public interface AccountRepository extends JpaRepository<Account, Long> {

    /**
     * 根据用户名查找账号
     *
     * @param username 登录用户名
     * @return 账号Optional包装
     */
    Optional<Account> findByUsername(String username);

    /**
     * 查找当前激活的账号（通常只有一个）
     *
     * @return 当前激活账号
     */
    Optional<Account> findByActiveTrue();

    /**
     * 查找所有在线状态的账号
     *
     * @param status 状态码（1表示在线）
     * @return 在线账号列表
     */
    List<Account> findByStatus(Integer status);
}
