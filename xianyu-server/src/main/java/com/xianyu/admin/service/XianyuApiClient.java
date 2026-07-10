package com.xianyu.admin.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

@Service
public class XianyuApiClient {
    private static final Logger log = LoggerFactory.getLogger(XianyuApiClient.class);
    private final HttpClient httpClient;
    public static final String XIANYU_BASE = "https://www.goofish.com";

    public XianyuApiClient() {
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(15))
                .followRedirects(HttpClient.Redirect.NORMAL)
                .build();
    }

    // 验证Cookie：通过检查Cookie字符串中的关键字段来判断是否有效
    public boolean validateCookies(String cookieStr) {
        if (cookieStr == null || cookieStr.isBlank()) return false;
        // 检查必要的登录Cookie是否存在
        boolean hasSession = cookieStr.contains("_m_h5_tk=") && cookieStr.contains("unb=");
        boolean hasCookie2 = cookieStr.contains("cookie2=");
        log.info("Cookie验证: hasSession={}, hasCookie2={}", hasSession, hasCookie2);
        return hasSession && hasCookie2;
    }

    // 从Cookie字符串中提取昵称
    public String getNickname(String cookieStr) {
        if (cookieStr == null) return "";
        // 从 tracknick 中提取
        int idx = cookieStr.indexOf("tracknick=");
        if (idx >= 0) {
            int start = idx + 10;
            int end = cookieStr.indexOf(";", start);
            if (end < 0) end = cookieStr.length();
            String nick = cookieStr.substring(start, end).trim();
            if (!nick.isEmpty()) return nick;
        }
        // 从 unb（用户ID）中读取
        idx = cookieStr.indexOf("unb=");
        if (idx >= 0) {
            int start = idx + 4;
            int end = cookieStr.indexOf(";", start);
            if (end < 0) end = cookieStr.length();
            return "用户" + cookieStr.substring(start, end).trim();
        }
        return "";
    }
}
