package com.xianyu.admin.controller;

import com.xianyu.admin.entity.Account;
import com.xianyu.admin.entity.Message;
import com.xianyu.admin.service.AccountService;
import com.xianyu.admin.service.MessageService;
import com.xianyu.admin.service.XianyuApiClient;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.*;
import java.io.File;
import java.nio.file.*;

@RestController
@RequestMapping("/api/bot")
public class BotController {
    private static final Logger log = LoggerFactory.getLogger(BotController.class);
    private final AccountService accountService;
    private final MessageService messageService;
    private final XianyuApiClient xianyuApi;
    private static final String WORK_DIR = "E:\\work\\xianyu\\xianyu-server";
    private static final String STATUS_FILE = WORK_DIR + "\\qr_status.json";
    private static final String COOKIE_FILE = WORK_DIR + "\\qr_cookies.txt";

    public BotController(AccountService as, MessageService ms, XianyuApiClient xa) {
        this.accountService = as; this.messageService = ms; this.xianyuApi = xa;
    }

    @PostMapping("/accounts/{id}/cookie")
    public ResponseEntity<?> saveCookie(@PathVariable Long id, @RequestBody Map<String, String> p) {
        String cookie = p.get("cookie");
        if (cookie == null || cookie.isBlank())
            return ResponseEntity.badRequest().body(Map.of("error", "cookie为空"));
        Account acc = accountService.getById(id);
        acc.setAuthCookie(cookie);
        boolean valid = xianyuApi.validateCookies(cookie);
        if (valid) {
            acc.setStatus(1);
            String nick = xianyuApi.getNickname(cookie);
            if (!nick.isBlank()) acc.setNickname(nick);
            log.info("Cookie验证成功: accountId={}", id);
        } else {
            acc.setStatus(2);
            log.warn("Cookie验证失败: accountId={}", id);
        }
        accountService.updateAccount(id, acc);
        return ResponseEntity.ok(Map.of("success", true, "valid", valid, "nickname",
            acc.getNickname() != null ? acc.getNickname() : ""));
    }

    @GetMapping("/accounts/{id}/cookie")
    public ResponseEntity<?> getCookie(@PathVariable Long id) {
        Account acc = accountService.getById(id);
        String c = acc.getAuthCookie();
        String preview = (c != null && c.length() > 20) ? c.substring(0,10)+"..."+c.substring(c.length()-10) : "";
        return ResponseEntity.ok(Map.of("hasCookie", c != null && !c.isBlank(),
            "preview", preview, "status", acc.getStatus(),
            "nickname", acc.getNickname() != null ? acc.getNickname() : ""));
    }

    @PostMapping("/messages/sync")
    public ResponseEntity<?> syncMessages(@RequestBody Map<String, List<Map<String, Object>>> payload) {
        List<Map<String, Object>> list = payload.getOrDefault("messages", Collections.emptyList());
        int saved = 0;
        for (Map<String, Object> item : list) {
            try {
                Long aid = ((Number) item.get("account_id")).longValue();
                String mid = (String) item.get("msg_id");
                if (messageService.existsByMsgId(mid)) continue;
                Message msg = new Message();
                msg.setAccountId(aid); msg.setMsgId(mid);
                msg.setSenderId((String) item.get("sender_id"));
                msg.setSenderName((String) item.getOrDefault("sender_name", ""));
                msg.setSenderAvatar((String) item.getOrDefault("sender_avatar", ""));
                msg.setContent((String) item.getOrDefault("content", ""));
                msg.setMsgType(item.get("msg_type") != null ? ((Number)item.get("msg_type")).intValue() : 1);
                msg.setDirection(item.get("direction") != null ? ((Number)item.get("direction")).intValue() : 0);
            String st = (String) item.getOrDefault("send_time", "");
            if (!st.isBlank()) { try { msg.setSendTime(java.time.LocalDateTime.parse(st)); } catch(Exception e){} }
                msg.setRead(false);
                messageService.saveMessage(msg); saved++;
            } catch (Exception e) { log.warn("err: {}", e.getMessage()); }
        }
        return ResponseEntity.ok(Map.of("success", true, "saved", saved));
    }

    // ---- QR Login API ----

    @PostMapping("/qr-login/start")
    public ResponseEntity<?> startQrLogin() {
        try {
            Files.deleteIfExists(Path.of(STATUS_FILE));
            Files.deleteIfExists(Path.of(COOKIE_FILE));
            log.info("QR登录已触发，请等待Node.js服务就绪");
            return ResponseEntity.ok(Map.of("success", true, "message", "QR登录已启动，请刷新页面查看二维码"));
        } catch (Exception e) {
            return ResponseEntity.ok(Map.of("success", false, "error", e.getMessage()));
        }
    }

    @GetMapping("/qr-login/status")
    public ResponseEntity<?> getQrStatus() {
        try {
            Map<String, Object> result = new HashMap<>();
            File f = new File(STATUS_FILE);
            if (!f.exists()) {
                result.put("status", "waiting");
                result.put("message", "等待二维码生成...");
                return ResponseEntity.ok(result);
            }
            String content = new String(Files.readAllBytes(Path.of(STATUS_FILE)));
            Map<String, Object> status = new HashMap<>();
            try {
                status = new com.fasterxml.jackson.databind.ObjectMapper().readValue(content, Map.class);
            } catch (Exception e) {
                status.put("status", "unknown");
                status.put("message", content);
            }
            result.putAll(status);

            // Extract nickname from status message
            if (content.contains("\"nickname\"")) {
                String[] parts = content.split("昵称: ");
                if (parts.length > 1) {
                    result.put("nickname", parts[1].replaceAll("[^\\u4e00-\\u9fa5a-zA-Z0-9]", "").substring(0, Math.min(20, parts[1].length())));
                }
            }

            // Check if cookies file exists
            File cf = new File(COOKIE_FILE);
            if (cf.exists()) {
                String cookieContent = new String(Files.readAllBytes(Path.of(COOKIE_FILE)));
                result.put("hasCookies", !cookieContent.isBlank());
            } else {
                result.put("hasCookies", false);
            }

            return ResponseEntity.ok(result);
        } catch (Exception e) {
            return ResponseEntity.ok(Map.of("status", "error", "message", e.getMessage()));
        }
    }

    @PostMapping("/qr-login/save/{accountId}")
    public ResponseEntity<?> saveQrLoginCookie(@PathVariable Long accountId) {
        try {
            File cf = new File(COOKIE_FILE);
            if (!cf.exists()) {
                return ResponseEntity.badRequest().body(Map.of("success", false, "message", "没有已保存的Cookie"));
            }
            String cookie = new String(Files.readAllBytes(Path.of(COOKIE_FILE)));
            if (cookie.isBlank()) {
                return ResponseEntity.badRequest().body(Map.of("success", false, "message", "Cookie为空"));
            }

            Account acc = accountService.getById(accountId);
            if (acc == null) {
                return ResponseEntity.badRequest().body(Map.of("success", false, "message", "账号不存在"));
            }

            acc.setAuthCookie(cookie);
            boolean valid = xianyuApi.validateCookies(cookie);
            if (valid) {
                acc.setStatus(1);
                String nick = xianyuApi.getNickname(cookie);
                if (!nick.isBlank()) acc.setNickname(nick);
                log.info("QR登录Cookie验证成功: accountId={}, nickname={}", accountId, acc.getNickname());
            } else {
                acc.setStatus(2);
                log.warn("QR登录Cookie验证失败: accountId={}", accountId);
            }
            accountService.updateAccount(accountId, acc);

            return ResponseEntity.ok(Map.of("success", true, "valid", valid, "nickname",
                acc.getNickname() != null ? acc.getNickname() : ""));
        } catch (Exception e) {
            return ResponseEntity.ok(Map.of("success", false, "error", e.getMessage()));
        }
    }

    @PostMapping("/messages/cleanup")
    public ResponseEntity<?> cleanupConvN() {
        List<Account> accounts = accountService.listAll();
        for (Account acc : accounts) {
            messageService.deleteConvNData(acc.getId());
        }
        return ResponseEntity.ok(Map.of("success", true, "message", "清理完成"));
    }

    @DeleteMapping("/messages/{accountId}")
    public ResponseEntity<?> deleteAllMessages(@PathVariable Long accountId) {
        messageService.deleteAllMessages(accountId);
        return ResponseEntity.ok(Map.of("success", true));
    }

    @PostMapping("/trigger-sync")
    public ResponseEntity<?> triggerSync() {
        try {
            String scriptPath = "E:\\work\\xianyu\\xianyu-bot\\sync_all.py";
            String venvPython = "E:\\work\\xianyu\\xianyu-bot\\venv\\Scripts\\python.exe";
            ProcessBuilder pb = new ProcessBuilder(venvPython, scriptPath);
            pb.directory(new java.io.File("E:\\work\\xianyu\\xianyu-bot"));
            pb.redirectErrorStream(true);
            Process p = pb.start();
            new Thread(() -> {
                try (java.io.BufferedReader br = new java.io.BufferedReader(
                        new java.io.InputStreamReader(p.getInputStream()))) {
                    String line;
                    while ((line = br.readLine()) != null) {
                        log.info("[sync] {}", line);
                    }
                    int exitCode = p.waitFor();
                    log.info("[sync] Process exited with code {}", exitCode);
                } catch (Exception e) {
                    log.error("[sync] Error reading output", e);
                }
            }).start();
            return ResponseEntity.ok(Map.of("success", true, "message", "同步任务已触发"));
        } catch (Exception e) {
            log.error("Failed to trigger sync", e);
            return ResponseEntity.ok(Map.of("success", false, "error", e.getMessage()));
        }
    }

    @PostMapping("/send-message")
    public ResponseEntity<?> sendMessage(@RequestBody Map<String, String> payload) {
        try {
            String accountId = payload.get("accountId");
            String senderId = payload.get("senderId");
            String content = payload.get("content");
            if (accountId == null || senderId == null || content == null) {
                return ResponseEntity.badRequest().body(Map.of("error", "缺少参数"));
            }
            String scriptPath = "E:\\work\\xianyu\\xianyu-bot\\send_msg.py";
            String venvPython = "E:\\work\\xianyu\\xianyu-bot\\venv\\Scripts\\python.exe";
            ProcessBuilder pb = new ProcessBuilder(venvPython, scriptPath, accountId, senderId, content);
            pb.directory(new java.io.File("E:\\work\\xianyu\\xianyu-bot"));
            pb.redirectErrorStream(true);
            Process p = pb.start();
            new Thread(() -> {
                try (java.io.BufferedReader br = new java.io.BufferedReader(
                        new java.io.InputStreamReader(p.getInputStream()))) {
                    String line;
                    while ((line = br.readLine()) != null) {
                        log.info("[send] {}", line);
                    }
                    int exitCode = p.waitFor();
                    log.info("[send] Process exited with code {}", exitCode);
                } catch (Exception e) {
                    log.error("[send] Error reading output", e);
                }
            }).start();
            return ResponseEntity.ok(Map.of("success", true, "message", "发送任务已触发"));
        } catch (Exception e) {
            log.error("Failed to send message", e);
            return ResponseEntity.ok(Map.of("success", false, "error", e.getMessage()));
        }
    }
}
