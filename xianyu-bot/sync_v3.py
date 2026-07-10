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
acc_id = acc["id"]; my_nick = acc.get("nickname","")
print(f"Account: {my_nick} (ID: {acc_id})")

cookies = []
for item in acc["authCookie"].split(";"):
    item=item.strip()
    if "=" not in item: continue
    n,v=item.split("=",1)
    cookies.append({"name":n,"value":v,"domain":".goofish.com","path":"/"})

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

# 1. Extract conversations with sidebar avatars
# 2. Also extract OUR OWN avatar from the page
my_avatar = page.evaluate("""() => {
    // Look for own avatar: typically in header/user icon area
    const imgs = document.querySelectorAll("img");
    for (const img of imgs) {
        const r = img.getBoundingClientRect();
        const src = (img.getAttribute("src")||"").trim();
        // Own avatar is usually in the top-right user menu, ~36x36
        if (r.width >= 30 && r.width <= 40 && r.height >= 30 && r.height <= 40
            && r.x > 900 && !src.includes("6000000006144")) {
            if (src.startsWith("//")) return "https:" + src;
            return src;
        }
    }
    return "";
}""")
print(f"My avatar: {my_avatar[:50] if my_avatar else 'not found'}")

# Save my avatar to account record
if my_avatar:
    api_post(f"/api/account/update/{acc_id}", {"avatarUrl": my_avatar})

# Extract conversations with avatars
conv_info = page.evaluate("""() => {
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
        name = name.replace(/\\u5df2\\u4ed8\\u597d|\\u597d\\u7684|\\u4e0d\\u5305\\u90ae|\\u5305\\u90ae|\\u5feb\\u7ed9ta\\u4e00\\u4e2a\\u8bc4\\u4ef7\\u5427\\uff5e|\\u53bb\\u8bc4\\u4ef7/g, "").trim();
        if (name.includes("\\u901a\\u77e5") || name === "unknown" || !name) continue;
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

convs = json.loads(conv_info)
print(f"Conversations: {len(convs)}")

# 3. Extract messages with DIRECTION detection
# FIX: Instead of relying on CSS classes (which use CSS modules hashes),
# use the actual message text content to determine direction.
# KEY HEURISTIC: If message text contains our own nickname "Ino不不" at the start,
# it's a SENT message (direction=1). Otherwise it's RECEIVED (direction=0).
print(f"\nMy nickname for direction detection: '{my_nick}'")

# Clean old data
print("Cleaning old data...")
try: api_post("/api/bot/messages/cleanup", {})
except: pass
try:
    req = urllib.request.Request(f"{BACKEND_URL}/api/bot/messages/{acc_id}", method="DELETE")
    with urllib.request.urlopen(req, timeout=10) as r: pass
except: pass

all_msgs = []; synced = 0; SYNCED = set()

for i, conv in enumerate(convs):
    name = conv["name"]; sid = conv["senderId"]; avatar = conv.get("avatar","")
    print(f"\n--- [{i}] {name} ---")
    try:
        items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
        valid = [it for it in items if it.bounding_box() and it.bounding_box()["width"] > 100]
        if i >= len(valid): print(f"  skip"); continue

        valid[i].scroll_into_view_if_needed(); time.sleep(0.5)
        valid[i].click(force=True); time.sleep(3)

        # Extract ALL text from chat panel
        chat_text = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if (!cm) return "";
            return cm.innerText;
        }""")

        # Also extract individual message rows (better for direction detection)
        msg_items = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if (!cm) return JSON.stringify([]);
            // Get all text blocks in the chat area
            const rows = [];
            const all = cm.querySelectorAll("div");
            for (const el of all) {
                const r = el.getBoundingClientRect();
                const t = (el.innerText||"").trim();
                if (!t||t.length<2) continue;
                if (r.width<80||r.width>800||r.height<18||r.height>600) continue;
                // Skip elements that contain other elements (non-leaf)
                if (el.querySelector("div") && el.querySelector("div").innerText.trim()===t) continue;
                rows.push({text:t.substring(0,500), x:Math.round(r.x), w:Math.round(r.width)});
            }
            return JSON.stringify(rows);
        }""")
        items_list = json.loads(msg_items)
        print(f"  Text items: {len(items_list)}")

        if not items_list:
            continue

        # Direction detection using nickname heuristic
        seen = set()
        for item in items_list:
            txt = item.get("text","").strip()
            x = item.get("x", 0)
            if not txt or txt in seen: continue
            seen.add(txt)

            # Determine direction:
            # 1) If text starts with our nickname (e.g. "Ino不不\n..."), it's SENT
            # 2) If text is short and contains known sent patterns, check harder
            # 3) Fallback: X position heuristic (> 400 = sent)

            is_sent = False
            # Check first line for our nickname
            lines = txt.split("\\n")
            first_line = lines[0].strip() if lines else ""
            if my_nick and first_line and first_line == my_nick:
                is_sent = True
            # Check for other sent indicators
            elif txt.strip() == "已读":
                is_sent = True  # "已读" receipts are always at the bottom
            elif x > 500:
                is_sent = True  # Far right = sent (in right-aligned layout)
            elif x < 250:
                is_sent = False  # Far left = received

            # For sent messages: sender is still the conversation partner
            # (direction=1 means "sent BY me TO this person")
            direction = 1 if is_sent else 0

            # Create msg_id and save
            content_hash = hashlib.md5(txt.encode()).hexdigest()[:16]
            mid = f"v3_{acc_id}_{sid}_{content_hash}_{direction}"
            if mid in SYNCED: continue; SYNCED.add(mid)

            all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                "sender_name":name,"sender_avatar":avatar,"msg_type":1,
                "content":txt[:500],"direction":direction,"item_id":"","item_title":"",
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
    print(f"  Final: {r.get('saved',0)}")

browser.close(); pw.stop()
print(f"\n===== Done: {synced} msgs, {len(convs)} conversations =====")
print(f"My avatar: {'saved' if my_avatar else 'not found'}")
