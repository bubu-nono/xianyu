package com.xianyu.admin.controller;

import com.xianyu.admin.dto.ConversationDTO;
import com.xianyu.admin.entity.Message;
import com.xianyu.admin.service.MessageService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/message")
@CrossOrigin(origins = "*")
public class MessageController {
    private static final Logger log = LoggerFactory.getLogger(MessageController.class);
    private final MessageService messageService;
    private final HttpClient httpClient = HttpClient.newHttpClient();

    public MessageController(MessageService messageService) { this.messageService = messageService; }

    @GetMapping("/conversations")
    public ResponseEntity<List<ConversationDTO>> conversations(@RequestParam Long accountId) {
        return ResponseEntity.ok(messageService.getConversations(accountId));
    }

    @GetMapping("/chat")
    public ResponseEntity<List<Message>> chatHistory(@RequestParam Long accountId, @RequestParam String senderId) {
        return ResponseEntity.ok(messageService.getChatHistory(accountId, senderId));
    }

    @PostMapping("/reply")
    public ResponseEntity<Message> reply(@RequestBody Map<String, String> payload) {
        Long accountId = Long.valueOf(payload.get("accountId"));
        String senderId = payload.get("senderId");
        String content = payload.get("content");
        // Save to local DB first
        Message saved = messageService.sendReply(accountId, senderId, content);
        // Then asynchronously trigger actual send to goofish.com
        final String sid = senderId;
        final String cnt = content;
        new Thread(() -> {
            try {
                String json = "{\"accountId\":\"" + accountId + "\",\"senderId\":\"" +
                    sid.replace("\"", "\\\"") + "\",\"content\":\"" +
                    cnt.replace("\"", "\\\"").replace("\n", "\\n") + "\"}";
                HttpRequest req = HttpRequest.newBuilder()
                    .uri(URI.create("http://localhost:8080/api/bot/send-message"))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(json))
                    .build();
                httpClient.send(req, HttpResponse.BodyHandlers.ofString());
            } catch (Exception e) {
                log.warn("[reply] Bot send trigger failed: {}", e.getMessage());
            }
        }).start();
        return ResponseEntity.ok(saved);
    }

    @GetMapping("/unread/all")
    public ResponseEntity<List<Message>> allUnread() {
        return ResponseEntity.ok(messageService.getAllUnreadMessages());
    }

    @GetMapping("/unread")
    public ResponseEntity<List<Message>> unread(@RequestParam Long accountId) {
        return ResponseEntity.ok(messageService.getUnreadMessages(accountId));
    }

    @GetMapping("/unread/count")
    public ResponseEntity<Map<String, Long>> unreadCount(@RequestParam Long accountId) {
        long count = messageService.countUnread(accountId);
        Map<String, Long> result = new HashMap<>();
        result.put("count", count);
        return ResponseEntity.ok(result);
    }

    @PostMapping("/read/{msgId}")
    public ResponseEntity<Map<String, Object>> markRead(@PathVariable Long msgId) {
        messageService.markAsRead(msgId);
        return ResponseEntity.ok(Map.of("success", true));
    }

    @PostMapping("/read/conversation")
    public ResponseEntity<Map<String, Object>> markConversationRead(@RequestBody Map<String, String> payload) {
        Long accountId = Long.valueOf(payload.get("accountId"));
        String senderId = payload.get("senderId");
        messageService.markConversationRead(accountId, senderId);
        return ResponseEntity.ok(Map.of("success", true));
    }

    @PostMapping("/read/all")
    public ResponseEntity<Map<String, Object>> markAllRead(@RequestParam Long accountId) {
        messageService.markAllAsRead(accountId);
        return ResponseEntity.ok(Map.of("success", true));
    }

    @PostMapping("/read/all-accounts")
    public ResponseEntity<Map<String, Object>> markAllAccountsRead() {
        messageService.markAllAccountsRead();
        return ResponseEntity.ok(Map.of("success", true));
    }
}
