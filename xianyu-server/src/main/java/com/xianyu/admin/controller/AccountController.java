package com.xianyu.admin.controller;

import com.xianyu.admin.entity.Account;
import com.xianyu.admin.service.AccountService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/account")
@CrossOrigin(origins = "*")
public class AccountController {
    private final AccountService accountService;
    public AccountController(AccountService accountService) { this.accountService = accountService; }

    @GetMapping("/list")
    public ResponseEntity<List<Account>> listAll() { return ResponseEntity.ok(accountService.listAll()); }

    @GetMapping("/active")
    public ResponseEntity<Account> getActive() {
        Account active = accountService.getActiveAccount();
        return ResponseEntity.ok(active);
    }

    @PostMapping("/add")
    public ResponseEntity<Account> add(@RequestBody Account account) {
        return ResponseEntity.ok(accountService.addAccount(account));
    }

    @PostMapping("/update/{id}")
    public ResponseEntity<Account> update(@PathVariable Long id, @RequestBody Account account) {
        return ResponseEntity.ok(accountService.updateAccount(id, account));
    }

    @PostMapping("/delete/{id}")
    public ResponseEntity<Map<String, Object>> delete(@PathVariable Long id) {
        accountService.deleteAccount(id);
        Map<String, Object> result = new HashMap<>();
        result.put("success", true); result.put("message", "删除成功");
        return ResponseEntity.ok(result);
    }

    @PostMapping("/switch/{id}")
    public ResponseEntity<Account> switchActive(@PathVariable Long id) {
        return ResponseEntity.ok(accountService.switchActiveAccount(id));
    }

    @PatchMapping("/{id}/avatar")
    public ResponseEntity<?> updateAvatar(@PathVariable Long id, @RequestBody Map<String, String> body) {
        String avatarUrl = body.get("avatarUrl");
        if (avatarUrl == null || avatarUrl.isBlank()) {
            return ResponseEntity.badRequest().body(Map.of("error", "avatarUrl 不能为空"));
        }
        accountService.updateAvatar(id, avatarUrl);
        return ResponseEntity.ok(Map.of("success", true));
    }
}
