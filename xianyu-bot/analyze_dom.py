import json, time, sys, io, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

req = urllib.request.Request("http://localhost:8080/api/account/list")
with urllib.request.urlopen(req, timeout=10) as r:
    accs = json.loads(r.read().decode("utf-8"))
acc = next((a for a in accs if a.get("status")==1 and a.get("authCookie")), None)
if not acc: raise Exception("no account")
cookie_str = acc["authCookie"]; nick = acc.get("nickname","")
print(f"Account: {nick}")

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
time.sleep(5); page.wait_for_load_state("networkidle", timeout=30000); time.sleep(3)

# Click first conversation
items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
valid = [it for it in items if it.bounding_box() and it.bounding_box()["width"] > 100]
if valid:
    valid[0].click(); time.sleep(4)

# Analyze the HTML structure of the chat area
analysis = page.evaluate("""() => {
    const cm = document.querySelector('[class*="chat-main"]');
    if (!cm) return "No chat area";
    
    // Get ALL element classes in chat area
    const allElements = cm.querySelectorAll("*");
    const classCounts = {};
    for (const el of allElements) {
        const cls = el.className || "";
        if (typeof cls !== "string") continue;
        for (const c of cls.split(" ")) {
            if (c.length > 8) classCounts[c] = (classCounts[c] || 0) + 1;
        }
    }
    
    // Sort by count desc, show top 30
    const sorted = Object.entries(classCounts).sort((a,b) => b[1]-a[1]);
    const result = ["=== Top classes in chat area ==="];
    for (const [cls, cnt] of sorted.slice(0, 30)) {
        result.push(cls + " (" + cnt + ")");
    }
    
    // Also get direct children structure, focusing on items with text
    result.push("\\n=== Direct children ===");
    for (const child of cm.children) {
        const r = child.getBoundingClientRect();
        const txt = (child.innerText||"").trim().replace(/\\n/g, " ").substring(0, 60);
        result.push(child.tagName + " [" + Math.round(r.x) + "," + Math.round(r.y) + " " + Math.round(r.width) + "x" + Math.round(r.height) + "] cls=" + (child.className||"").substring(0,40) + " txt=[" + txt + "]");
    }
    
    // Find actual message elements by looking for those with meaningful text
    // that are NOT system messages or timestamps
    result.push("\\n=== Actual message elements (leaf nodes with text > 5 chars) ===");
    function findMsgs(el, depth) {
        if (depth > 8) return;
        const r = el.getBoundingClientRect();
        const txt = (el.innerText||"").trim();
        if (r.width > 30 && r.height > 15 && txt.length > 5 && txt.length < 500 && el.children.length === 0) {
            result.push("  depth=" + depth + " " + Math.round(r.x) + "," + Math.round(r.y) + " " + Math.round(r.width) + "x" + Math.round(r.height) + " cls=" + (el.className||"").substring(0,30) + " txt=" + txt.substring(0,50).replace(/\\n/g, "|"));
        }
        for (const child of el.children) findMsgs(child, depth+1);
    }
    for (const child of cm.children) findMsgs(child, 1);
    
    return result.join("\\n");
}""")
print(analysis)
browser.close(); pw.stop()
