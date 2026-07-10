# 闲鱼多账号管理 Bot — Playwright 自动化

## 概述

`xianyu-bot` 是一个基于 **Playwright** 的浏览器自动化工具，用于管理闲鱼账号的登录态、消息同步和心跳保活。

### 核心能力

| 能力 | 说明 |
|------|------|
| **登录态管理** | 通过二维码扫码登录，持久化 Cookie + localStorage 到本地 |
| **会话恢复** | 下次启动自动加载已保存的会话，无需重复扫码 |
| **心跳保活** | 定时访问闲鱼页面，维持 session 不过期 |
| **会话检测** | 定期完整检查登录状态，发现过期自动提示重新扫码 |
| **消息同步** | 从闲鱼消息页面提取新消息，推送至 Java 后端 |
| **多账号** | 支持添加多个闲鱼账号，轮流管理（扩展中） |

### 架构

```
┌─────────────────────────────────────────┐
│              xianyu-bot (Python)          │
│                                           │
│  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ browser.py │  │ login.py  │  │syncer.py│ │
│  │ 浏览器管理  │  │ 登录/扫码  │  │消息同步  │ │
│  └─────┬────┘  └─────┬────┘  └───┬────┘ │
│        │              │            │        │
│  ┌─────┴──────────────┴────────────┴────┐ │
│  │          api_client.py                │ │
│  │    HTTP → Java Backend (REST API)     │ │
│  └──────────────────┬───────────────────┘ │
└─────────────────────┼─────────────────────┘
                      │ POST /api/bot/*
                      ▼
┌─────────────────────────────────────────┐
│        xianyu-server (Java Spring Boot)  │
│  - BotController: 接收同步数据           │
│  - MessageService: 存储消息到 DB          │
│  - WebSocket: 推送新消息到前端             │
│  - AccountService: 账号状态管理            │
└─────────────────────────────────────────┘
                      ▲
                      │ WebSocket
┌─────────────────────────────────────────┐
│        xianyu-web (Vue 3 Frontend)       │
│  实时展示消息、管理账号                    │
└─────────────────────────────────────────┘
```

---

## 快速开始

### 1. 安装依赖

```bash
# Python 依赖
pip install -r xianyu-bot/requirements.txt

# 下载 Playwright 浏览器（Chromium）
playwright install chromium
```

### 2. 启动 Java 后端

```bash
cd xianyu-server
mvn spring-boot:run
```

启动后后端默认监听 `http://localhost:8080`。  
如果不想用模拟消息刷屏，可以加参数禁用：

```bash
mvn spring-boot:run -Dxianyu.mock-messages=false
```

### 3. 启动前端（可选）

```bash
cd xianyu-web
npm run dev
```

### 4. 添加闲鱼账号并登录

```bash
cd xianyu-bot

# 添加账号（交互式输入别名和手机号）
python bot.py --add

# 启动 Bot（首次登录会打开浏览器，需要扫码）
python bot.py
```

首次运行时会弹出 Chromium 浏览器窗口，跳转到淘宝登录页。  
**使用闲鱼 App 扫码登录**，登录成功后 Bot 会自动持久化会话。

### 5. 后续使用

之后启动 Bot 会自动恢复之前保存的会话：

```bash
# 有头模式（可以看到浏览器在做什么）
python bot.py

# 无头模式（后台运行）
python bot.py --headless
```

当会话过期时，Bot 会自动提示并进入等待扫码模式。

---

## 项目结构

```
xianyu-bot/
├── bot.py                 # 主入口：CLI 解析、主循环
├── config.py              # 全局配置（URL、间隔、路径）
├── browser.py             # Playwright 浏览器管理 + Context 持久化
├── login.py               # 登录流程（扫码 + 会话恢复）
├── heartbeat.py           # 心跳保活 + 会话有效性检测
├── syncer.py              # 消息同步器（从闲鱼提取 → 推送到后端）
├── api_client.py          # Java 后端 HTTP 客户端
├── models.py              # 数据模型定义
├── requirements.txt       # Python 依赖
├── storage/               # 持久化目录（每个账号一个子目录）
│   ├── 主号/
│   │   ├── config.json    # 账号配置
│   │   └── storage.json   # Playwright Context（Cookie + localStorage）
│   └── 小号A/
│       ├── config.json
│       └── storage.json
└── README.md              # 本文件

xianyu-server/
└── src/main/java/com/xianyu/admin/controller/
    └── BotController.java  # Bot 对接 REST API（新增）
```

---

## 配置说明

所有配置集中在 `xianyu-bot/config.py`，可按需修改：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `HEARTBEAT_INTERVAL_SECONDS` | 60 | 心跳间隔（秒），Bot 定期访问闲鱼保持会话 |
| `MESSAGE_SYNC_INTERVAL_SECONDS` | 30 | 消息拉取间隔（秒） |
| `SESSION_CHECK_INTERVAL_SECONDS` | 300 | 完整会话检查间隔（秒），检测 Cookie 是否过期 |
| `BACKEND_BASE_URL` | `http://localhost:8080` | Java 后端地址 |
| `BROWSER_HEADLESS` | False | 是否无头模式（首次登录需要 False 来扫码） |

---

## Bot ↔ 后端 API 接口

Bot 通过以下 REST API 与 Java 后端通信：

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/bot/accounts` | Bot 注册新账号 |
| POST | `/api/bot/accounts/{id}/status` | 更新账号在线状态 |
| POST | `/api/bot/accounts/{id}/heartbeat` | Bot 心跳 |
| POST | `/api/bot/messages/sync` | 批量推送同步消息 |
| GET | `/api/bot/messages/exists?msgId=xxx` | 查重（可选） |

所有请求需携带请求头 `X-Bot-Api-Key: xianyu-bot-2024`。

---

## 闲鱼 DOM 选择器适配

`xianyu-bot/login.py` 和 `xianyu-bot/syncer.py` 中的 DOM 选择器需要根据闲鱼 Web 页面的实际结构调整。

**常见适配点：**

1. **登录检测选择器** (`LOGGED_IN_INDICATORS`)  
   检测页面上哪些元素表示"已登录"，例如用户头像、昵称区域。

2. **二维码选择器** (`QR_CODE_SELECTORS`)  
   寻找登录页中二维码图片的选择器。

3. **消息提取选择器**  
   从消息列表提取会话条目、发送者昵称、内容、时间的选择器。

> 闲鱼的 Web 页面可能会改版，如果 Bot 无法正常工作，打开浏览器 DevTools 查看最新的 DOM 结构，更新 `login.py` 和 `syncer.py` 中的选择器即可。

---

## 常见问题

### Q: 会话能维持多久？

取决于闲鱼/淘宝的 Cookie 有效期。通常是 **几天到一周** 左右。  
Bot 会定时心跳（访问页面）来延长会话有效期。  
完全过期后需要重新扫码。

### Q: 能被闲鱼检测到是自动化吗？

Playwright 使用了真实的 Chromium 浏览器引擎，与真人操作非常接近。  
Bot 做了以下反检测：

- `--disable-blink-features=AutomationControlled`
- 使用真实的 Chrome User-Agent
- 非无头模式时用户可直接观察操作过程
- 心跳间隔合理（60s），不会触发频率限制

### Q: 如何处理风控？

如果闲鱼要求滑块验证、短信验证或人脸识别，**Bot 会暂停并提示你手动操作**。  
浏览器窗口会保持打开状态，你完成验证后 Bot 自动继续。

### Q: 支持多个账号同时管理吗？

当前版本支持多个账号配置，但主循环一次只管理一个账号。多账号轮询功能在规划中。
