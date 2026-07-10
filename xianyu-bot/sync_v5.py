import json, hashlib, time, sys, io, os, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def api_get(p):
    req = urllib.request.Request(f"{BACKEND_URL}{p}")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))
def api_post(p, d):
    req = urllib.request.Request(f"{BACKEND_URL}{p}", data=json.dumps(d).encode("utf-8"), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))
def api_patch(p, d):
    req = urllib.request.Request(f"{BACKEND_URL}{p}", data=json.dumps(d).encode("utf-8"), headers={"Content-Type":"application/json"}, method="PATCH")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))

accs = api_get("/api/account/list")
acc = next((a for a in accs if a.get("status")==1 and a.get("authCookie")), None)
if not acc: raise Exception("no account")
acc_id = acc["id"]; my_nick = acc.get("nickname","")
print(f"Account: {my_nick} (ID: {acc_id})")

cookies = []
for item in acc["authCookie"].split(";"):
    item=item.strip()
    if "=" not in item: continue
    n,v=item.split("=",1)
    cookies.append({"name":n,"value":v,"domain":".goofish.com","path":"/"})

from playwright.sync_api import sync_playwright
pw = sync_playwright().start()
browser = pw.chromium.launch(channel="chrome", headless=False, args=["--disable-blink-features=AutomationControlled","--no-sandbox"])
context = browser.new_context(viewport={"width":1400,"height":900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server":PROXY_URL})
page = context.new_page()
context.add_cookies(cookies)
page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5); page.wait_for_load_state("networkidle", timeout=30000); time.sleep(3)

# 1. Extract conversations
convs = page.evaluate("""() => {
    const aside = document.querySelector("aside");
    if (!aside) return "[]";
    let items = aside.querySelectorAll('[class*="conversation-item"],[class*="ConvItem"]');
    if (!items||!items.length) items = aside.querySelectorAll(':scope>div[class], div[class*="item"]');
    const result = []; const seen = new Set();
    for (const item of items) {
        const r = item.getBoundingClientRect();
        if (r.width < 100 || r.height < 40) continue;
        let nameEl = item.querySelector('[class*="nick"],[class*="Nick"]');
        let name = nameEl ? nameEl.innerText.trim() : "";
        if (!name) {
            const parts = (item.innerText||"").split(String.fromCharCode(10));
            name = parts.length > 0 ? parts[0].trim() : "unknown";
        }
        name = name.replace(/[\s]*[\d\u2010-\u2015\u002d]+[\u5143\u00a5]?[\s]*$/g, "").trim();
        name = name.replace(/\[.*?\]/g, "").trim();
        name = name.replace(/\u4ea4\u6613(?:\\u6210\u529f|\u5173\u95ed|\u53d6\u6d88)/g, "").trim();
        name = name.replace(/\u5df2\u4ed8\u597d|\u597d\u7684|\u4e0d\u5305\u90ae|\u5305\u90ae|\u5feb\u7ed9ta\u4e00\u4e2a\u8bc4\u4ef7\u5427\uff5e|\u53bb\u8bc4\u4ef7/g, "").trim();
        if (name.includes("\u901a\u77e5") || !name) continue;
        let avatar = "";
        for (const img of item.querySelectorAll("img")) {
            const src = (img.getAttribute("src") || "").trim();
            if (!src || src.startsWith("data:") || src.includes("6000000006144")) continue;
            const ir = img.getBoundingClientRect();
            if (Math.abs(ir.width - 44) > 10) continue;
            avatar = src; break;
        }
        if (!avatar) {
            for (const img of item.querySelectorAll("img")) {
                const src = (img.getAttribute("src") || "").trim();
                if (!src || src.startsWith("data:") || src.includes("6000000006144")) continue;
                avatar = src; break;
            }
        }
        if (avatar && avatar.startsWith("//")) avatar = "https:" + avatar;
        const sid = "user_" + name.replace(/[^\w\u4e00-\u9fa5]/g, "_");
        if (seen.has(sid)) continue; seen.add(sid);
        result.push({senderId: sid, name: name, avatar: avatar});
    }
    return JSON.stringify(result);
}""")
convs = json.loads(convs)
print(f"Conversations: {len(convs)}")
for i,c in enumerate(convs):
    a = "yes" if c.get("avatar") else "no"
    print(f"  [{i}] {c['name']} avatar={a}")

# Clean old data
print("Cleaning...")
try:
    req = urllib.request.Request(f"{BACKEND_URL}/api/bot/messages/2", method="DELETE")
    with urllib.request.urlopen(req, timeout=10) as r: pass
except: pass

all_msgs = []; synced = 0; SYNCED = set(); own_avatar = ""

# Sync each conversation
for i, conv in enumerate(convs):
    name = conv["name"]; sid = conv["senderId"]; avatar = conv.get("avatar","")
    print(f"\n--- [{i}] {name} ---")
    try:
        items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
        valid = [it for it in items if it.bounding_box() and it.bounding_box()["width"] > 100]
        if i >= len(valid): print(f"  skip"); continue
        valid[i].scroll_into_view_if_needed(); time.sleep(0.5)
        valid[i].click(force=True); time.sleep(4)

        # Try to get own avatar from header after first click
        if i == 0:
            own_avatar = page.evaluate("""() => {
                const tb = document.querySelector('[class*="topbar"]');
                if (!tb) return "";
                const imgs = tb.querySelectorAll("img");
                for (const img of imgs) {
                    const src = (img.getAttribute("src")||"").trim();
                    if (!src || src.startsWith("data:") || src.includes("6000000006144")) continue;
                    if (src.startsWith("//")) return "https:" + src;
                    return src;
                }
                return "";
            }""")
            if own_avatar:
                print(f"  Own avatar: {own_avatar[:50]}")
                api_patch(f"/api/account/{acc_id}/avatar", {"avatarUrl": own_avatar})

        # Extract messages using proper DOM structure
        msg_data = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if (!cm) return JSON.stringify([]);
            // Get all rows in DOM order
            const rows = cm.querySelectorAll('[class*="message-row"]');
            const msgs = [];
            for (const row of rows) {
                // Check for left (received) vs right (sent) text element
                const leftEl = row.querySelector('[class*="message-text-left"]');
                const rightEl = row.querySelector('[class*="message-text-right"]');
                const textEl = leftEl || rightEl;
                if (!textEl) continue;
                const txt = (textEl.innerText||"").trim();
                if (!txt || txt.length < 1) continue;
                const dir = rightEl ? 1 : 0;
                msgs.push({text: txt.substring(0, 500), direction: dir});
            }
            return JSON.stringify(msgs);
        }""")
        msgs = json.loads(msg_data)
        # Print direction breakdown
        left_count = sum(1 for m in msgs if m.get("direction") == 0)
        right_count = sum(1 for m in msgs if m.get("direction") == 1)
        print(f"  Messages: {len(msgs)} (left={left_count}, right={right_count})")

        seen = set()
        for m in msgs:
            txt = m.get("text","")[:500]; dr = m.get("direction", 0)
            if not txt: continue
            key = txt[:50]
            if key in seen: continue; seen.add(key)
            mid = "v5_" + hashlib.md5(txt.encode()).hexdigest()[:16] + "_" + str(dr)
            if mid in SYNCED: continue; SYNCED.add(mid)
            all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                "sender_name":name,"sender_avatar":avatar,"msg_type":1,"content":txt[:500],
                "direction":dr,"item_id":"","item_title":"",
                "send_time":time.strftime("%Y-%m-%dT%H:%M:%S")})
        if len(all_msgs) >= 100:
            r = api_post("/api/bot/messages/sync",{"messages":all_msgs})
            synced += r.get("saved",0); all_msgs = []
            print(f"  Batch: {r.get('saved',0)}")
    except Exception as e:
        print(f"  Error: {e}"); import traceback; traceback.print_exc()
        continue

if all_msgs:
    r = api_post("/api/bot/messages/sync",{"messages":all_msgs})
    synced += r.get("saved",0)
print(f"\n===== Done: {synced} msgs =====")
print(f"Own avatar: {own_avatar[:50] if own_avatar else 'not found'}")
browser.close(); pw.stop()
