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

# Extract conversations with avatars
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
        name = name.replace(/[\\s]*[\\d\\-\\u5e74\\u6708\\u65e5\\u5206\\u949f\\u79d2\\u524d\\u540e\\u5c0f\\u65f6\\u521a\\u521a\\u6628\\u5929\\u4eca\\u5929\\u5143\\u00a5]+$/g, "").trim();
        name = name.replace(/\\[.*?\\]/g, "").trim();
        name = name.replace(/\\u4ea4\\u6613(?:\\u6210\\u529f|\\u5173\\u95ed|\\u53d6\\u6d88)/g, "").trim();
        if (name.includes("\\u901a\\u77e5") || !name) continue;
        let avatar = "";
        for (const img of item.querySelectorAll("img")) {
            const src = (img.getAttribute("src") || "").trim();
            const ir = img.getBoundingClientRect();
            if (!src || src.startsWith("data:") || src.includes("6000000006144")) continue;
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
        const sid = "user_" + name.replace(/[^\\w\\u4e00-\\u9fa5]/g, "_");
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

# Will extract own avatar after clicking first conversation
my_avatar = ""
    // Look for own avatar in the user dropdown/header area (top-right)
    const imgs = document.querySelectorAll("img");
    for (const img of imgs) {
        const r = img.getBoundingClientRect();
        const src = (img.getAttribute("src")||"").trim();
        if (r.width >= 28 && r.width <= 40 && r.height >= 28 && r.height <= 40
            && r.x > 800 && !src.includes("6000000006144") && !src.startsWith("data:")) {
            if (src.startsWith("//")) return "https:" + src;
            return src;
        }
    }
    return "";
}""")
if my_avatar:
    print(f"My avatar: {my_avatar[:60]}")
    api_post(f"/api/account/update/{acc_id}", {"avatarUrl": my_avatar})

# Clean old data
print("Cleaning...")
try:
    req = urllib.request.Request(f"{BACKEND_URL}/api/bot/messages/2", method="DELETE")
    with urllib.request.urlopen(req, timeout=10) as r: pass
except: pass

# Sync each conversation with PROPER message extraction
all_msgs = []; synced = 0; SYNCED = set()

# KEY JS: Extract messages using ACTUAL DOM structure
# message-row--pIWaXNhZ = message row container
# message-text-left--Wvuv8NsL = left-aligned (received)
# message-text-right--Vhy6k0cY = right-aligned (sent)
# message-text--zV88pB7N = actual message text
GET_MSGS_JS = """() => {
    const cm = document.querySelector('[class*="chat-main"]');
    if (!cm) return JSON.stringify([]);
    // Find the message list container
    const msgList = cm.querySelector('[class*="message-list"]') || cm;
    // Find all message rows
    const rows = msgList.querySelectorAll('[class*="message-row"]');
    const msgs = [];
    for (const row of rows) {
        // Determine direction from class
        const cls = row.className || "";
        const isRight = cls.includes("message-text-right") || cls.includes("right") || cls.includes("self") || cls.includes("send") || cls.includes("me");
        const isLeft = cls.includes("message-text-left") || cls.includes("left") || cls.includes("other") || cls.includes("receive");
        // Get text from message text element
        const textEl = row.querySelector('[class*="message-text"]');
        if (!textEl) continue;
        const txt = (textEl.innerText||"").trim();
        if (!txt || txt.length < 1) continue;
        msgs.push({text: txt.substring(0, 500), direction: isRight ? 1 : 0});
    }
    return JSON.stringify(msgs);
}"""

GET_MSGS_FALLBACK = """() => {
    const cm = document.querySelector('[class*="chat-main"]');
    if (!cm) return JSON.stringify([]);
    const allDivs = cm.querySelectorAll("div");
    const msgs = [];
    for (const d of allDivs) {
        const t = (d.innerText||"").trim();
        if (!t||t.length<2) continue;
        const r = d.getBoundingClientRect();
        if (r.width<80||r.width>700||r.height<18||r.height>500) continue;
        msgs.push({text:t.substring(0,500), dir: r.x>400?1:0});
    }
    return JSON.stringify(msgs);
}"""

for i, conv in enumerate(convs):
    name = conv["name"]; sid = conv["senderId"]; avatar = conv.get("avatar","")
    print(f"\n--- [{i}] {name} ---")
    try:
        items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
        valid = [it for it in items if it.bounding_box() and it.bounding_box()["width"] > 100]
        if i >= len(valid): print(f"  skip"); continue
        valid[i].scroll_into_view_if_needed(); time.sleep(0.5)
        valid[i].click(force=True); time.sleep(4)

        # Try primary extraction method
        msg_data = page.evaluate(GET_MSGS_JS)
        msgs = json.loads(msg_data)
        if not msgs:
            msg_data = page.evaluate(GET_MSGS_FALLBACK)
            msgs = json.loads(msg_data)
        print(f"  Messages: {len(msgs)}")

        seen = set()
        for m in msgs:
            txt = m.get("text","")[:500]
            dr = m.get("direction", m.get("dir", 0))
            if not txt: continue
            # Dedup by first 50 chars
            key = txt[:50]
            if key in seen: continue; seen.add(key)
            mid = "v4_" + hashlib.md5(txt.encode()).hexdigest()[:16] + "_" + str(dr)
            if mid in SYNCED: continue; SYNCED.add(mid)
            all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                "sender_name":name,"sender_avatar":avatar,"msg_type":1,
                "content":txt[:500],"direction":dr,"item_id":"","item_title":"",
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
browser.close(); pw.stop()
