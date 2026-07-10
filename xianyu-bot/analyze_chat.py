import sys, io; sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import json, time, sys, urllib.request

# Get account
req = urllib.request.Request("http://localhost:8080/api/account/list")
with urllib.request.urlopen(req, timeout=10) as r:
    accs = json.loads(r.read().decode("utf-8"))
acc = next((a for a in accs if a.get("status")==1 and a.get("authCookie")), None)
if not acc: raise Exception("no account")
cookie_str = acc["authCookie"]

cookies = []
for item in cookie_str.split(";"):
    item=item.strip()
    if "=" not in item: continue
    n,v=item.split("=",1)
    cookies.append({"name":n,"value":v,"domain":".goofish.com","path":"/"})

from playwright.sync_api import sync_playwright
pw = sync_playwright().start()
browser = pw.chromium.launch(channel="chrome", headless=False,
    args=["--disable-blink-features=AutomationControlled","--no-sandbox"])
context = browser.new_context(viewport={"width":1400,"height":900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server":"http://127.0.0.1:18780"})
page = context.new_page()
context.add_cookies(cookies)

page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)

# Click first conversation to load messages
items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
valid = [it for it in items if it.bounding_box() and it.bounding_box()["width"] > 100]
if valid:
    valid[0].click()
    time.sleep(4)

# Analyze chat message DOM structure
analysis = page.evaluate("""() => {
    const cm = document.querySelector('[class*="chat-main"],[class*="msg-list"]');
    if (!cm) return "No chat area";
    const result = [];
    
    // Get ALL classes in chat area
    const allElements = cm.querySelectorAll("*");
    const classSet = new Set();
    for (const el of allElements) {
        if (el.className && typeof el.className === "string") {
            for (const cls of el.className.split(" ")) {
                if (cls.length > 5) classSet.add(cls);
            }
        }
    }
    result.push("=== Chat area classes ===");
    for (const cls of [...classSet].slice(0, 40)) result.push(cls);
    
    // Get direct children of chat-main structure
    result.push("\\n=== Direct children of chat-main ===");
    for (const child of cm.children) {
        const r = child.getBoundingClientRect();
        result.push(child.tagName + " class=" + (child.className||"").substring(0,60) + " " + Math.round(r.width)+"x"+Math.round(r.height)+" text="+(child.innerText||"").substring(0,30).replace(/\\n/g," "));
    }
    
    // Find message rows more deeply
    result.push("\\n=== Deep div structure (depth<=5) ===");
    function walk(el, depth) {
        if (depth > 5) return;
        const r = el.getBoundingClientRect();
        const text = (el.innerText||"").trim().substring(0,30);
        if (r.width > 50 && r.height > 15 && text) {
            result.push("  ".repeat(depth) + el.tagName + " class=" + (el.className||"").substring(0,40) + " " + Math.round(r.x)+","+Math.round(r.y)+" " + Math.round(r.width)+"x"+Math.round(r.height) + " txt=[" + text.replace(/\\n/g," ")+"]");
        }
        for (const child of el.children) walk(child, depth+1);
    }
    for (const child of cm.children) walk(child, 1);
    
    return result.join("\\n");
}""")

print(analysis)
page.screenshot(path="xianyu-bot/im_chat_analysis.png")
print("\\nScreenshot saved")

browser.close()
pw.stop()

