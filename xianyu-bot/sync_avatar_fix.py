import json, hashlib, time, sys, os, urllib.request
BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def api_get(p):
    req = urllib.request.Request(f"{BACKEND_URL}{p}")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))
def api_post(p, d):
    req = urllib.request.Request(f"{BACKEND_URL}{p}", data=json.dumps(d).encode("utf-8"), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))

# Get account
accs = api_get("/api/account/list")
acc = next((a for a in accs if a.get("status")==1 and a.get("authCookie")), None)
if not acc: raise Exception("no account")
acc_id = acc["id"]; nick = acc.get("nickname","")
print(f"Account: {nick} (ID: {acc_id})")

# Parse cookies
cookies = []
for item in acc["authCookie"].split(";"):
    item=item.strip()
    if "=" not in item: continue
    n,v=item.split("=",1)
    cookies.append({"name":n,"value":v,"domain":".goofish.com","path":"/"})

# Browser
print("Starting browser...")
from playwright.sync_api import sync_playwright
pw = sync_playwright().start()
browser = pw.chromium.launch(channel="chrome", headless=False,
    args=["--disable-blink-features=AutomationControlled","--no-sandbox"])
context = browser.new_context(viewport={"width":1400,"height":900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server":PROXY_URL})
page = context.new_page()
context.add_cookies(cookies)

page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)
print(f"Loaded: {page.url}")

# Extract conversations with REAL avatars
# Key fix: avatar URLs are protocol-relative (//img.alicdn.com/...) and need https: prepended
convs = page.evaluate("""() => {
    const aside = document.querySelector("aside");
    if (!aside) return "[]";

    let items = aside.querySelectorAll('[class*="conversation-item"],[class*="ConvItem"]');
    if (!items||!items.length) items = aside.querySelectorAll(':scope>div[class], div[class*="item"]');

    const result = [];
    const seen = new Set();

    for (const item of items) {
        const r = item.getBoundingClientRect();
        if (r.width < 100 || r.height < 40) continue;

        // Get name
        let nameEl = item.querySelector('[class*="nick"],[class*="Nick"]');
        let name = nameEl ? nameEl.innerText.trim() : "";
        if (!name) {
            const parts = (item.innerText||"").split(String.fromCharCode(10));
            name = parts.length > 0 ? parts[0].trim() : "unknown";
        }
        // Clean name - remove trailing digits, prices, timestamps
        name = name.replace(/[\\s]*[\\d\\-\\u5e74\\u6708\\u65e5\\u5206\\u949f\\u79d2\\u524d\\u540e\\u5c0f\\u65f6\\u521a\\u521a\\u6628\\u5929\\u4eca\\u5929\\u5143\\u00a5]+$/g, "").trim();
        name = name.replace(/\\[.*?\\]/g, "").trim();
        name = name.replace(/\\u4ea4\\u6613(?:\\u6210\\u529f|\\u5173\\u95ed|\\u53d6\\u6d88)/g, "").trim();
        name = name.replace(/\\u5df2\\u4ed8\\u597d|\\u597d\\u7684|\\u4e0d\\u5305\\u90ae|\\u5305\\u90ae|\\u5feb\\u7ed9ta\\u4e00\\u4e2a\\u8bc4\\u4ef7\\u5427\\uff5e|\\u53bb\\u8bc4\\u4ef7/g, "").trim();

        if (name.includes("\\u901a\\u77e5") || name === "unknown" || !name) continue;

        // IMPORTANT FIX: Extract avatar URL properly
        // Real avatars are at x=192 with 44x44 size, URLs are protocol-relative //img.alicdn.com/...
        // Default "no avatar" image has id "6000000006144" in URL
        let avatar = "";
        for (const img of item.querySelectorAll("img")) {
            const src = (img.getAttribute("src") || "").trim();
            const ir = img.getBoundingClientRect();
            if (!src || src.startsWith("data:")) continue;
            // Skip the default no-avatar placeholder
            if (src.includes("6000000006144")) continue;
            // Avatar images in sidebar are typically 44x44
            if (Math.abs(ir.width - 44) > 10) continue;
            avatar = src;
            break;
        }
        // If no 44x44 avatar found, try any image in the item that isn't the default
        if (!avatar) {
            for (const img of item.querySelectorAll("img")) {
                const src = (img.getAttribute("src") || "").trim();
                if (!src || src.startsWith("data:") || src.includes("6000000006144")) continue;
                avatar = src;
                break;
            }
        }
        // Prepend https: to protocol-relative URLs
        if (avatar && avatar.startsWith("//")) avatar = "https:" + avatar;

        // Dedup by name
        const sid = "user_" + name.replace(/[^\\w\\u4e00-\\u9fa5]/g, "_");
        if (seen.has(sid)) continue;
        seen.add(sid);

        result.push({senderId: sid, name: name, avatar: avatar});
    }
    return JSON.stringify(result);
}""")

convs = json.loads(convs)
print(f"Found {len(convs)} conversations:")
for i,c in enumerate(convs):
    a = c.get("avatar","")
    a_preview = a[:60] if a else "(none)"
    print(f"  [{i}] {c['name']} avatar={a_preview}")

# Now sync messages for each conversation
# First cleanup old data to avoid duplicates
print("\nCleaning old data...")
try:
    api_post("/api/bot/messages/cleanup", {})
except: pass

all_msgs = []; synced = 0; SYNCED = set()

JS_MSGS = """() => {
    const cm = document.querySelector('[class*="chat-main"],[class*="msg-list"],[class*="ChatMain"]');
    if (!cm) return JSON.stringify([]);

    // Try to find actual message bubbles
    const items = cm.querySelectorAll('[class*="msg-content"],[class*="bubble"],[class*="text-content"]');
    if (items.length > 3) {
        const msgs = [];
        for (const item of items) {
            const t = (item.innerText||"").trim();
            if (!t||t.length<2) continue;
            const r = item.getBoundingClientRect();
            let p = item.parentElement;
            let isSent = false;
            while (p && p !== cm) {
                const pc = p.className||"";
                if (/right|send|me|self|mine/i.test(pc)) { isSent = true; break; }
                if (/left|other|receive/i.test(pc)) { break; }
                p = p.parentElement;
            }
            msgs.push({text: t.substring(0,500), direction: isSent ? 1 : (r.x > 300 ? 1 : 0)});
        }
        return JSON.stringify(msgs);
    }

    // Fallback: getAll sizable elements
    const all = cm.querySelectorAll("div");
    const msgs = [];
    for (const d of all) {
        const t = (d.innerText||"").trim();
        if (!t||t.length<2) continue;
        const r = d.getBoundingClientRect();
        if (r.width<80||r.width>700||r.height<18||r.height>500) continue;
        msgs.push({text: t.substring(0,500), direction: r.x > 300 ? 1 : 0});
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

        # Click conversation
        valid[i].scroll_into_view_if_needed()
        time.sleep(0.5)
        valid[i].click(force=True)
        time.sleep(3)

        # Wait for chat to load
        loaded = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if (!cm) return false;
            const t = cm.innerText;
            return t.length > 50 && !t.includes("选择");
        }""")

        # Try to get better avatar from right panel header
        header_avatars = page.evaluate("""() => {
            const imgs = document.querySelectorAll("img");
            const results = [];
            for (const img of imgs) {
                const r = img.getBoundingClientRect();
                const src = (img.getAttribute("src")||"").trim();
                // Avatars in header are typically 32-50px, on right side (x > 350)
                if (r.width >= 30 && r.width <= 55 && r.height >= 30 && r.height <= 55
                    && r.x > 350 && r.x < 600) {
                    results.push({src: src, x: r.x, y: r.y, w: r.width});
                }
            }
            return JSON.stringify(results);
        }""")
        header_avs = json.loads(header_avatars)
        if header_avs:
            # Pick the one that's NOT the default
            for ha in header_avs:
                s = ha["src"]
                if "6000000006144" not in s:
                    if s.startswith("//"): s = "https:" + s
                    avatar = s
                    print(f"  Header avatar: {s[:60]}")
                    break

        if not loaded:
            print(f"  Chat not loaded, saving conversation metadata only")
            # Still save the conversation with avatar even without messages
            mid = f"xy_{acc_id}_{sid}_metadata"
            if mid not in SYNCED:
                SYNCED.add(mid)
                all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                    "sender_name":name,"sender_avatar":avatar,"msg_type":1,
                    "content":"","direction":0,"item_id":"","item_title":"",
                    "send_time":time.strftime("%Y-%m-%dT%H:%M:%S")})
            continue

        # Extract messages
        msg_data = page.evaluate(JS_MSGS)
        msgs = json.loads(msg_data)
        print(f"  Msgs: {len(msgs)}")

        seen = set()
        for m in msgs:
            txt = m.get("text","")[:500]
            dr = m.get("direction", 0)
            if not txt: continue
            key = txt[:40]
            if key in seen: continue; seen.add(key)
            mid = "xy_" + hashlib.md5(txt.encode()).hexdigest()[:16] + "_" + str(dr) + "_" + str(int(time.time()))
            if mid in SYNCED: continue; SYNCED.add(mid)
            all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                "sender_name":name,"sender_avatar":avatar,"msg_type":1,
                "content":txt,"direction":dr,"item_id":"","item_title":"",
                "send_time":time.strftime("%Y-%m-%dT%H:%M:%S")})

        if len(all_msgs) >= 100:
            r = api_post("/api/bot/messages/sync",{"messages":all_msgs})
            synced += r.get("saved",0); all_msgs = []
            print(f"  Batch: {r.get('saved',0)}")

    except Exception as e:
        print(f"  Error: {e}")
        import traceback; traceback.print_exc()
        continue

if all_msgs:
    r = api_post("/api/bot/messages/sync",{"messages":all_msgs})
    synced += r.get("saved",0)

# Save avatar URL to account record
if convs:
    # Pick first real avatar found
    for c in convs:
        if c.get("avatar"):
            try:
                api_post(f"/api/account/update/{acc_id}", {"avatarUrl": c["avatar"]})
                print(f"\nUpdated account avatar")
                break
            except: pass

browser.close(); pw.stop()
print(f"\n===== Sync complete: {synced} msgs, {len(convs)} conversations with avatars =====")
