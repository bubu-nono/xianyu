package com.xianyu.admin.task;

import com.xianyu.admin.entity.Account;
import com.xianyu.admin.entity.Message;
import com.xianyu.admin.service.AccountService;
import com.xianyu.admin.service.MessageService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Random;
import java.util.UUID;

@ConditionalOnProperty(name = "xianyu.mock-messages", havingValue = "true", matchIfMissing = true)
@Component
public class MessageSyncTask {
    private static final Logger log = LoggerFactory.getLogger(MessageSyncTask.class);
    private final AccountService accountService;
    private final MessageService messageService;
    private final Random random = new Random();
    private static final String[] MOCK_CONTENTS = {
        "这个商品还在吗？", "可以便宜点吗？", "包邮吗？", "什么时候发货？",
        "成色怎么样？", "有发票吗？", "支持当面交易吗？", "能拍个视频看看吗？"
    };
    private static final String[] MOCK_SENDERS = {
        "买家小王", "闲鱼用户9527", "爱购物的猫", "追梦人", "二手达人", "闲置处理中", "校园代理", "数码爱好者"
    };

    public MessageSyncTask(AccountService accountService, MessageService messageService) {
        this.accountService = accountService;
        this.messageService = messageService;
    }

    @Scheduled(fixedRate = 10000)
    public void syncMessages() {
        List<Account> accounts = accountService.listAll();
        if (accounts.isEmpty()) return;
        if (random.nextInt(100) < 30) {
            Account account = accounts.get(random.nextInt(accounts.size()));
            Message message = new Message();
            message.setAccountId(account.getId());
            message.setMsgId(UUID.randomUUID().toString());
            message.setSenderId("user_" + random.nextInt(10000));
            message.setSenderName(MOCK_SENDERS[random.nextInt(MOCK_SENDERS.length)]);
            message.setSenderAvatar("https://picsum.photos/seed/" + random.nextInt(100) + "/100");
            message.setMsgType(1);
            message.setContent(MOCK_CONTENTS[random.nextInt(MOCK_CONTENTS.length)]);
            message.setRead(false);
            message.setItemId("item_" + random.nextInt(1000));
            message.setItemTitle("模拟商品标题 " + random.nextInt(100));
            message.setSendTime(LocalDateTime.now());
            messageService.saveMessage(message);
            log.info("模拟推送新消息: accountId={}, content={}", account.getId(), message.getContent());
        }
    }
}