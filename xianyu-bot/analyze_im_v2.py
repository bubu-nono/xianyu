import json, hashlib, time, sys, os, urllib.request
BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def api_get(p):
    req = urllib.request.Request(f"{BACKEND_URL}{p}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

def api_post(p, d):
    req = urllib.request.Request(f"{BACKEND_URL}{p}", data=json.dumps(d).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

# 1. Find account
accs = api_get("/api/account/list")
acc = next((a for a in accs if a.get("status") == 1 and a.get("authCookie")), None)
if not acc: raise Exception("No account")
acc_id = acc["id"]; nick = acc.get("nickname", "")
print(f"Account: {nick} (ID: {acc_id})")

# 2. Parse cookies + start browser
cookies = []
for item in acc["authCookie"].split(";"):
    item = item.strip()
    if "=" not in item: continue
    n, v = item.split("=", 1)
    cookies.append({"name": n, "value": v, "domain": ".goofish.com", "path": "/"})

print("Starting browser...")
from playwright.sync_api import sync_playwright
pw = sync_playwright().start()
browser = pw.chromium.launch(channel="chrome", headless=False,
    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
context = browser.new_context(viewport={"width": 1400, "height": 900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server": PROXY_URL})
page = context.new_page()
context.add_cookies(cookies)

# 3. Navigate to IM
page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)
print(f"Loaded: {page.url}")

# 4. Analyze page structure
print("Page analysis...")
info = page.evaluate("""() => {
    const result = [];
    // Get all class names in the page
    const cls = document.querySelector("aside[class*='sider']") || document.querySelector("aside");
    if (!cls) return "No aside found";
    
    result.push("Aside tag: " + cls.tagName);
    result.push("Aside classes: " + (cls.className || '').substring(0,100));
    result.push("Aside size: " + cls.getBoundingClientRect().width + "x" + cls.getBoundingClientRect().height);
    
    // Find chat area
    const main = document.querySelector("main") || document.querySelector("[class*='main']") || document.querySelector("[class*='chat']");
    if (main) {
        result.push("Main/chat classes: " + (main.className || '').substring(0,100));
        result.push("Main/chat size: " + main.getBoundingClientRect().width + "x" + main.getBoundingClientRect().height);
        
        // Get all meaningful text in the chat area
        const texts = [];
        for (const el of main.querySelectorAll("*")) {
            if (el.children.length === 0 && el.innerText && el.innerText.trim().length > 0) {
                const t = el.innerText.trim();
                if (t.length > 1 && t.length < 100) texts.push(t.substring(0,60));
            }
        }
        result.push("Chat texts: " + JSON.stringify(texts.slice(0,20)));
    }
    
    return result.join("\\n");
}""")
print(info)

# Screenshot to understand layout
page.screenshot(path="xianyu-bot/im_analysis.png")
print("Screenshot saved to xianyu-bot/im_analysis.png")

browser.close()
pw.stop()
