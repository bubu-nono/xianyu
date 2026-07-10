package com.xianyu.admin.service;

import com.xianyu.admin.entity.Account;
import com.xianyu.admin.repository.AccountRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;

@Service
public class AccountService {
    private static final Logger log = LoggerFactory.getLogger(AccountService.class);
    private final AccountRepository accountRepository;

    public AccountService(AccountRepository accountRepository) {
        this.accountRepository = accountRepository;
    }

    public List<Account> listAll() { return accountRepository.findAll(); }

    public Account getById(Long id) {
        return accountRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("账号不存在: " + id));
    }

    @Transactional
    public Account addAccount(Account account) {
        account.setActive(false);
        account.setStatus(0);
        Account saved = accountRepository.save(account);
        log.info("添加账号成功: id={}, alias={}", saved.getId(), saved.getAlias());
        return saved;
    }

    @Transactional
    public Account updateAccount(Long id, Account account) {
        Account exist = getById(id);
        if (account.getAlias() != null) exist.setAlias(account.getAlias());
        if (account.getUsername() != null) exist.setUsername(account.getUsername());
        if (account.getAuthCookie() != null) exist.setAuthCookie(account.getAuthCookie());
        if (account.getAuthToken() != null) exist.setAuthToken(account.getAuthToken());
        if (account.getAvatarUrl() != null) exist.setAvatarUrl(account.getAvatarUrl());
        if (account.getNickname() != null) exist.setNickname(account.getNickname());
        return accountRepository.save(exist);
    }

    @Transactional
    public void deleteAccount(Long id) {
        accountRepository.deleteById(id);
        log.info("删除账号: id={}", id);
    }

    @Transactional
    public Account switchActiveAccount(Long id) {
        List<Account> all = accountRepository.findAll();
        for (Account acc : all) acc.setActive(acc.getId().equals(id));
        accountRepository.saveAll(all);
        Account active = getById(id);
        log.info("切换当前账号: id={}, alias={}", id, active.getAlias());
        return active;
    }

    public Account getActiveAccount() {
        return accountRepository.findByActiveTrue().orElse(null);
    }

    @Transactional
    public void updateUnreadCount(Long accountId, Integer unreadCount) {
        Account account = getById(accountId);
        account.setUnreadCount(unreadCount);
        accountRepository.save(account);
    }

    @Transactional
    public void updateAvatar(Long id, String avatarUrl) {
        Account account = getById(id);
        account.setAvatarUrl(avatarUrl);
        accountRepository.save(account);
        log.info("更新头像: id={}", id);
    }
}
