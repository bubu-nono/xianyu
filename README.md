# 闲鱼多账号管理后台 (Xianyu Multi-Account Manager)

一个基于 Spring Boot + Vue 3 的 Web 管理后台，用于集中管理多个闲鱼账号，提供实时消息推送、聊天回复、商品上下架等功能。

## 功能特性

- **多账号管理** - 添加、编辑、删除多个闲鱼账号，左侧一键切换
- **微信风格聊天** - 按客户聚合会话，支持消息气泡展示和在线回复
- **实时消息通知** - WebSocket 长连接推送，新消息即时提醒
- **商品管理** - 商品发布、编辑、上架、下架、删除
- **消息中心** - 汇总所有账号未读消息，支持一键已读和跳转聊天

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Spring Boot 2.7.18 + JDK 17 + JPA + WebSocket |
| 前端 | Vue 3 + Vite + Pinia + Element Plus |
| 数据库 | H2（开发）/ MySQL（生产） |
| 实时通信 | WebSocket |

## 项目结构

```
xianyu/
├── pom.xml                        # 父POM
├── xianyu-server/                 # 后端服务
│   ├── pom.xml
│   └── src/main/java/com/xianyu/admin/
│       ├── XianyuAdminApplication.java  # 启动类
│       ├── config/                     # 配置（WebSocket、初始化数据）
│       ├── controller/                 # REST API（账号/商品/消息）
│       ├── dto/                        # 数据传输对象
│       ├── entity/                     # 实体（Account/Product/Message）
│       ├── repository/                 # JPA 数据访问层
│       ├── service/                    # 业务逻辑层
│       ├── task/                       # 定时任务（模拟消息推送）
│       └── websocket/                  # WebSocket 处理器
├── xianyu-web/                  # 前端
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── router/                     # 路由配置
│       ├── api/                        # 接口封装
│       ├── stores/                     # Pinia 状态管理
│       └── views/                      # 页面（聊天/商品/消息中心）
└── README.md
```

## 快速开始

### 环境要求

- JDK 17+
- Maven 3.6+
- Node.js 18+

### 启动后端

```bash
cd xianyu-server
mvn spring-boot:run
```

后端运行在 `http://localhost:8080`

H2 数据库控制台：`http://localhost:8080/h2-console`

### 启动前端

```bash
cd xianyu-web
npm install
npm run dev
```

前端运行在 `http://localhost:3000`

## 切换到 MySQL

修改 `xianyu-server/src/main/resources/application.yml`：

```yaml
spring:
  datasource:
    url: jdbc:mysql://localhost:3306/xianyudb?useUnicode=true&characterEncoding=utf-8&serverTimezone=Asia/Shanghai
    driver-class-name: com.mysql.cj.jdbc.Driver
    username: root
    password: your_password
  jpa:
    hibernate:
      ddl-auto: update
    properties:
      hibernate:
        dialect: org.hibernate.dialect.MySQL8Dialect
```

## 接入真实闲鱼账号

> **注意**：当前项目为管理后台框架，消息同步和商品操作使用模拟数据。接入真实闲鱼需要：

1. 在「账号管理」中填入闲鱼登录凭证（Cookie / Token）
2. 将 `MessageSyncTask` 中的模拟逻辑替换为真实的闲鱼 API 调用
3. 商品的上架/下架接口对接闲鱼发布 API

## License

MIT
