"""
闲鱼完整消息同步器 - 全自动执行
"""
import sys, os, json, time, re, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def api_get(path):
    req = urllib.request.Request(f"{BACKEND_URL}{path}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

def api_post(path, data):
    req = urllib.request.Request(
        f"{BACKEND_URL}{path}", data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

def get_account():
    accounts = api_get("/api/account/list")
    for acc in accounts:
        if acc.get("status") == 1 and acc.get("authCookie"):
            return acc
    raise Exception("无已登录账号")

SYNCED_MSG_IDS = set()

def save_messages(account_id, messages):
    if not messages: return 0
    # 去重
    new_msgs = [m for m in messages if m["msg_id"] not in SYNCED_MSG_IDS]
    if not new_msgs: return 0
    result = api_post("/api/bot/messages/sync", {"messages": new_msgs})
    saved = result.get("saved", 0)
    for m in new_msgs:
        SYNCED_MSG_IDS.add(m["msg_id"])
    return saved

def parse_cookies(cookie_str):
    cookies = []
    for item in cookie_str.split(";"):
        item = item.strip()
        if "=" not in item: continue
        name, value = item.split("=", 1)
        cookies.append({"name": name, "value": value, "domain": ".goofish.com", "path": "/"})
    return cookies

print("===== 闲鱼消息同步器 v2 =====\n")

# 1. 获取账号信息
account = get_account()
account_id = account["id"]
cookie_str = account["authCookie"]
nickname = account.get("nickname", "")
print(f"账号: {nickname} (ID: {account_id})")

# 2. 启动浏览器
print("\n启动浏览器...")
pw = sync_playwright().start()
browser = pw.chromium.launch(
    channel="chrome", headless=False,
    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
context = browser.new_context(
    viewport={"width": 1400, "height": 800},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server": PROXY_URL})
page = context.new_page()

# 3. 注入Cookie
cookies = parse_cookies(cookie_str)
context.add_cookies(cookies)
print(f"已注入 {len(cookies)} 个Cookie")

# 4. 导航到IM页面
print("\n打开闲鱼IM页面...")
page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
print(f"URL: {page.url}")

# 5. 等待页面加载完成
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)
print("页面加载完成")

# 6. 分析页面结构 - 查找会话列表容器
print("\n分析页面结构...")
page_info = page.evaluate("""() => {
    // 1. 查找aside
    const aside = document.querySelector('aside');
    // 2. 查找主要区域
    const main = document.querySelector('main') || document.querySelector('[class*="main"]');
    // 3. 查找layout
    const layout = document.querySelector('[class*="layout"]');
    // 4. 查找聊天容器
    const chatContainer = document.querySelector('[class*="chat"]');
    
    const result = {};
    if (aside) {
        const items = aside.querySelectorAll(':scope > *, [class*="item"], [class*="conversation"], li, div');
        result.aside = {
            width: aside.getBoundingClientRect().width,
            height: aside.getBoundingClientRect().height,
            children: Array.from(items).slice(0, 30).map(el => ({
                tag: el.tagName,
                class: (el.className || '').substring(0, 60),
                text: (el.innerText || '').replace(/\\s+/g, ' ').trim().substring(0, 80),
                w: Math.round(el.getBoundingClientRect().width),
                h: Math.round(el.getBoundingClientRect().height)
            }))
        };
    }
    
    // 获取完整DOM结构
    result.allClasses = Array.from(document.querySelectorAll('[class]'))
        .map(el => el.className)
        .filter(c => c && c.length > 5)
        .slice(0, 50);
    
    return JSON.stringify(result);
}""")

info = json.loads(page_info)
print(f"All classes (first 50):")
for cls in info.get("allClasses", []):
    print(f"  {cls}")

if info.get("aside"):
    print(f"\nAside ({info['aside']['width']}x{info['aside']['height']}):")
    for child in info["aside"]["children"]:
        print(f"  <{child['tag']}> [{child['w']}x{child['h']}] class={child['class'][:40]} text=\"{child['text'][:50]}\"")

# 7. 截图
page.screenshot(path="xianyu-bot/im_page.png", full_page=False)
print(f"\n截图已保存")

# 8. 尝试提取会话列表中的用户信息
print("\n提取会话列表...")
conversations_raw = page.evaluate("""() => {
    const aside = document.querySelector('aside');
    if (!aside) return JSON.stringify({error: 'no aside'});
    
    const items = aside.querySelectorAll(':scope > *, [class*="item"], [class*="conversation"], li, div');
    const conversations = [];
    
    for (const item of items) {
        const rect = item.getBoundingClientRect();
        // 过滤太小或太大的元素
        if (rect.width < 50 || rect.height < 30 || rect.width > 600) continue;
        
        const text = item.innerText.replace(/\\s+/g, ' ').trim();
        if (!text || text.length < 3) continue;
        
        // 查找头像
        const avatars = item.querySelectorAll('img');
        let avatar = '';
        for (const img of avatars) {
            const src = img.getAttribute('src') || '';
            if (src.includes('alicdn') || src.includes('avatar')) {
                avatar = src;
                break;
            }
        }
        
        // 获取item id
        const itemLink = item.querySelector('a');
        
        conversations.push({
            text: text.substring(0, 200),
            avatar: avatar.substring(0, 200),
            x: Math.round(rect.x), y: Math.round(rect.y),
            w: Math.round(rect.width), h: Math.round(rect.height)
        });
    }
    
    return JSON.stringify(conversations);
}""")

convs = json.loads(conversations_raw)
if isinstance(convs, dict) and convs.get("error"):
    print(f"  Error: {convs['error']}")
else:
    print(f"  找到 {len(convs)} 个潜在会话:")
    for i, c in enumerate(convs):
        print(f"  [{i}] y={c['y']} \"{c['text'][:60]}\" avatar={c['avatar'][:60]}")

# 9. 尝试使用Playwright滚动和点击
print("\n\n尝试点击会话项并提取消息...")

# 使用通用选择器查找所有可点击的会话项
potential_selectors = [
    ".conversation-item--JReyg97P",
    "[class*=conversation-item]",
    "[class*=conversation]",
    "aside [class*=item]",
    "aside a",
    "aside li",
    "aside div[class]"
]

print("请查看截图确认页面布局...")

# 清理
browser.close()
pw.stop()
print("\n===== 首次分析完成 =====")
