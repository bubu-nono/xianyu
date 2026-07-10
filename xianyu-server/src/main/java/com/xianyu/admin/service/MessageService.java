package com.xianyu.admin.service;

import com.xianyu.admin.dto.ConversationDTO;
import com.xianyu.admin.entity.Message;
import com.xianyu.admin.repository.MessageRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;

@Service
public class MessageService {
    private static final Logger log = LoggerFactory.getLogger(MessageService.class);
    private final MessageRepository messageRepository;
    private final AccountService accountService;

    public MessageService(MessageRepository messageRepository, AccountService accountService) {
        this.messageRepository = messageRepository;
        this.accountService = accountService;
    }

    public List<ConversationDTO> getConversations(Long accountId) {
        List<Message> allMessages = messageRepository.findByAccountIdOrderByReceivedAtDesc(accountId);
        Map<String, Message> latestBySender = new LinkedHashMap<>();
        Map<String, Long> unreadBySender = new HashMap<>();
        for (Message msg : allMessages) {
            String key = msg.getSenderId();
            if (!latestBySender.containsKey(key)) latestBySender.put(key, msg);
            if (Boolean.FALSE.equals(msg.getRead())) unreadBySender.merge(key, 1L, Long::sum);
        }
        List<ConversationDTO> conversations = new ArrayList<>();
        // Sort by lastMessageTime descending (most recent first)
        // use index counter to break ties
        final int[] idx = {0};
        for (Map.Entry<String, Message> entry : latestBySender.entrySet()) {
            Message msg = entry.getValue();
            ConversationDTO dto = new ConversationDTO();
            dto.setSenderId(msg.getSenderId());
            dto.setSenderName(msg.getSenderName());
            dto.setSenderAvatar(msg.getSenderAvatar());
            dto.setLastMessage(msg.getContent());
            dto.setLastMessageTime(msg.getReceivedAt());
            dto.setUnreadCount(unreadBySender.getOrDefault(entry.getKey(), 0L).intValue());
            dto.setItemTitle(msg.getItemTitle());
            conversations.add(dto);
        }
        // Sort by lastMessageTime descending, then by original index
        conversations.sort((a, b) -> {
            if (a.getLastMessageTime() != null && b.getLastMessageTime() != null) {
                int cmp = b.getLastMessageTime().compareTo(a.getLastMessageTime());
                if (cmp != 0) return cmp;
            }
            return 0;
        });
        return conversations;
    }

    public List<Message> getChatHistory(Long accountId, String senderId) {
        return messageRepository.findByAccountIdAndSenderIdOrderByReceivedAtAsc(accountId, senderId);
    }

    public List<Message> getAllUnreadMessages() {
        return messageRepository.findByReadOrderByReceivedAtDesc(false);
    }

    public List<Message> getUnreadMessages(Long accountId) {
        return messageRepository.findByAccountIdAndRead(accountId, false);
    }

    public long countUnread(Long accountId) {
        return messageRepository.countByAccountIdAndRead(accountId, false);
    }

    @Transactional
    public Message saveMessage(Message message) {
        Message saved = messageRepository.save(message);
        long unread = countUnread(message.getAccountId());
        accountService.updateUnreadCount(message.getAccountId(), (int) unread);
        log.info("保存消息: id={}, accountId={}, type={}", saved.getId(), saved.getAccountId(), saved.getMsgType());
        return saved;
    }

    @Transactional
    public Message sendReply(Long accountId, String senderId, String content) {
        List<Message> history = messageRepository.findByAccountIdAndSenderIdOrderByReceivedAtAsc(accountId, senderId);
        String senderName = "", senderAvatar = "", itemId = "", itemTitle = "";
        if (!history.isEmpty()) {
            Message last = history.get(history.size() - 1);
            senderName = last.getSenderName();
            senderAvatar = last.getSenderAvatar();
            itemId = last.getItemId();
            itemTitle = last.getItemTitle();
        }
        Message reply = new Message();
        reply.setAccountId(accountId);
        reply.setMsgId(UUID.randomUUID().toString());
        reply.setSenderId(senderId);
        reply.setSenderName(senderName);
        reply.setSenderAvatar(senderAvatar);
        reply.setMsgType(1);
        reply.setContent(content);
        reply.setDirection(1);
        reply.setRead(true);
        reply.setItemId(itemId);
        reply.setItemTitle(itemTitle);
        reply.setSendTime(java.time.LocalDateTime.now());
        Message saved = messageRepository.save(reply);
        log.info("发送回复: accountId={}, senderId={}, content={}", accountId, senderId, content);
        return saved;
    }

    @Transactional
    public void markAsRead(Long msgId) {
        Message message = messageRepository.findById(msgId).orElse(null);
        if (message != null) {
            message.setRead(true);
            messageRepository.save(message);
            long unread = countUnread(message.getAccountId());
            accountService.updateUnreadCount(message.getAccountId(), (int) unread);
        }
    }

    @Transactional
    public void markConversationRead(Long accountId, String senderId) {
        messageRepository.markReadByAccountIdAndSenderId(accountId, senderId);
        long unread = countUnread(accountId);
        accountService.updateUnreadCount(accountId, (int) unread);
    }

    @Transactional
    public void markAllAsRead(Long accountId) {
        messageRepository.markAllAsReadByAccountId(accountId);
        accountService.updateUnreadCount(accountId, 0);
    }

    @Transactional
    public void markAllAccountsRead() {
        List<Message> allUnread = messageRepository.findByReadOrderByReceivedAtDesc(false);
        for (Message msg : allUnread) msg.setRead(true);
        messageRepository.saveAll(allUnread);
        accountService.listAll().forEach(acc -> acc.setUnreadCount(0));
    }

    public boolean existsByMsgId(String msgId) {
        return messageRepository.existsByMsgId(msgId);
    }

    @Transactional
    public void deleteConvNData(Long accountId) {
        for (int i = 0; i <= 20; i++) {
            String senderId = "user_conv_" + i;
            messageRepository.deleteBySenderId(senderId);
        }
        log.info("Cleaned up conv_N data for accountId={}", accountId);
    }

    @Transactional
    public void deleteAllMessages(Long accountId) {
        messageRepository.deleteByAccountId(accountId);
        log.info("Deleted all messages for accountId={}", accountId);
    }
}
