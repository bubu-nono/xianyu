package com.xianyu.admin.config;

import com.xianyu.admin.entity.Account;
import com.xianyu.admin.repository.AccountRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

// 禁用演示数据：设置 xianyu.init-demo-data=false
@ConditionalOnProperty(name = "xianyu.init-demo-data", havingValue = "true")
@Component
public class InitDataConfig {
    private static final Logger log = LoggerFactory.getLogger(InitDataConfig.class);
    private final AccountRepository accountRepository;
    public InitDataConfig(AccountRepository accountRepository) { this.accountRepository = accountRepository; }
}
