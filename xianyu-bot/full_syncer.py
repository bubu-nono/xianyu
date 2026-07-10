"""
闲鱼完整消息同步器 - 使用Playwright + 系统Chrome
功能:
1. 导航到闲鱼IM页面
2. 注入Cookie保持登录态
3. 提取所有会话列表
4. 点击每个会话获取完整聊天记录
5. 提取真实头像
6. 保存到后端API
"""
import sys
import os
import json
import time
import re
import urllib.request
import urllib.error
from datetime import datetime
from playwright.sync_api import sync_playwright

BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def backend_get(path):
    """GET请求后端API"""
    req = urllib.request.Request(f"{BACKEND_URL}{path}")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  GET {path} 失败: {e}")
        return None

def backend_post(path, data):
    """POST请求后端API"""
    req = urllib.request.Request(
        f"{BACKEND_URL}{path}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  POST {path} 失败: {e}")
        return None

class XianyuMessageSyncer:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None
        self.account_id = None
        self.cookie_str = None
        self.account_nickname = ""

    def get_account_info(self):
        """从后端获取账号信息"""
        accounts = backend_get("/api/account/list")
        if not accounts:
            raise Exception("没有找到任何账号")
        for acc in accounts:
            if acc.get("status") == 1 and acc.get("authCookie"):
                self.account_id = acc["id"]
                self.cookie_str = acc["authCookie"]
                self.account_nickname = acc.get("nickname", "")
                print(f"使用账号: {self.account_nickname} (ID: {self.account_id})")
                return
        raise Exception("没有找到已登录的账号(需要Cookie)")

    def parse_cookies(self):
        """将cookie字符串转换为Playwright cookie列表"""
        cookies = []
        for item in self.cookie_str.split(";"):
            item = item.strip()
            if "=" not in item:
                continue
            name, value = item.split("=", 1)
            cookies.append({
                "name": name,
                "value": value,
                "domain": ".goofish.com",
                "path": "/"
            })
        return cookies

    def start_browser(self):
        """启动浏览器并设置Cookie"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            channel="chrome",
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ]
        )
        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            proxy={"server": PROXY_URL}
        )
        self.page = self.context.new_page()

    def inject_cookies(self):
        """注入Cookie到浏览器"""
        cookies = self.parse_cookies()
        self.context.add_cookies(cookies)
        print(f"已注入 {len(cookies)} 个Cookie")

    def goto_im_page(self):
        """导航到闲鱼IM页面"""
        print("正在打开闲鱼IM页面...")
        self.page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
        time.sleep(5)
        print(f"当前URL: {self.page.url}")
        print(f"页面标题: {self.page.title()}")

    def save_messages(self, messages):
        """保存消息到后端"""
        if not messages:
            return 0
        result = backend_post("/api/bot/messages/sync", {"messages": messages})
        if result:
            saved = result.get("saved", 0)
            print(f"    保存了 {saved} 条消息到后端")
            return saved
        return 0

    def run(self):
        print("===== 闲鱼消息同步器启动 =====")
        try:
            self.get_account_info()
            self.start_browser()
            self.inject_cookies()
            self.goto_im_page()
            
            input("\n=== 浏览器已打开，请观察页面 ===")
            print("按回车继续提取数据...")
            
            print("\n===== 开始提取会话数据 =====")
            
            # 1. 先通过evaluate获取DOM结构
            dom_info = self.page.evaluate("""() => {
                // 获取所有可见的元素，了解页面布局
                const allElements = document.querySelectorAll('*');
                const results = [];
                for (const el of allElements) {
                    if (el.children.length > 0) continue; // 只取叶子节点
                    const rect = el.getBoundingClientRect();
                    const text = (el.innerText || '').trim();
                    if (text && rect.width > 30 && rect.height > 20 && 
                        rect.width < 800 && text.length < 200) {
                        results.push({
                            tag: el.tagName,
                            cls: (el.className || '').substring(0, 60),
                            text: text.substring(0, 60),
                            x: Math.round(rect.x),
                            y: Math.round(rect.y),
                            w: Math.round(rect.width),
                            h: Math.round(rect.height)
                        });
                    }
                }
                // 排序: 按y坐标(行)排序，再按x坐标(列)
                results.sort((a, b) => a.y - b.y || a.x - b.x);
                return JSON.stringify(results.slice(0, 100));
            }""")
            
            items = json.loads(dom_info)
            print(f"\nDOM可见元素({len(items)}项):")
            for item in items:
                print(f"  [{item['x']:4},{item['y']:4}] {item['w']}x{item['h']:<4} <{item['tag']}> {item['cls'][:40]} \"{item['text'][:40]}\"")
            
            # 2. 截图了解布局
            self.page.screenshot(path="xianyu-bot/screenshot_im.png", full_page=True)
            print("\n截图已保存: xianyu-bot/screenshot_im.png")
            
            # 3. 提取会话列表侧边栏
            sidebar = self.page.evaluate("""() => {
                // 查找左侧边栏中的可点击项
                const aside = document.querySelector('aside');
                if (!aside) return 'No aside found';
                
                const items = aside.querySelectorAll('[class*="conversation"], li, [class*="item"]');
                const results = [];
                for (const item of items) {
                    const text = item.innerText?.trim() || '';
                    const cls = item.className || '';
                    const html = item.innerHTML.substring(0, 200);
                    const rect = item.getBoundingClientRect();
                    results.push({
                        text: text.substring(0, 100),
                        class: cls.substring(0, 60),
                        html: html,
                        x: Math.round(rect.x), y: Math.round(rect.y),
                        w: Math.round(rect.width), h: Math.round(rect.height)
                    });
                }
                return JSON.stringify(results);
            }""")
            print(f"\n侧边栏内容:\n{sidebar}")
            
            input("\n按回车关闭浏览器...")
        finally:
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        print("===== 同步完成 =====")

if __name__ == "__main__":
    syncer = XianyuMessageSyncer()
    syncer.run()
