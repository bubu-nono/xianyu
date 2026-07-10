import json, hashlib, time, sys, os, urllib.request
BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

def api_get(p):
    req = urllib.request.Request(f"{BACKEND_URL}{p}")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))
def api_post(p, d):
    req = urllib.request.Request(f"{BACKEND_URL}{p}", data=json.dumps(d).encode("utf-8"), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode("utf-8"))

# Account
accs = api_get("/api/account/list")
acc = next((a for a in accs if a.get("status")==1 and a.get("authCookie")), None)
if not acc: raise Exception("No account")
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

# Navigate
page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)

# Extract conversations
convs = page.evaluate("""() => {
    const aside = document.querySelector("aside");
    if(!aside) return "[]";
    // Find conversation items by class or structure
    let items = aside.querySelectorAll('[class*="conversation-item"],[class*="ConvItem"]');
    if(!items||!items.length) items = aside.querySelectorAll(':scope>div[class], div[class*="item"]');
    const result = [];
    for(const item of items){
        const r=item.getBoundingClientRect();
        if(r.width<100||r.height<40) continue;
        // Get name from nick element or first text
        let nameEl = item.querySelector('[class*="nick"],[class*="Nick"]');
        let name = nameEl ? nameEl.innerText.trim() : "";
        if(!name){
            const parts = (item.innerText||"").split(String.fromCharCode(10));
            name = parts[0] ? parts[0].trim() : "unknown";
        }
        // Clean name
        name = name.replace(/[\s]*[\d\u2010-\u2015\-]+[\u5143\u00a5]?[\s]*$/g,"").trim();
        name = name.replace(/\[.*?\]/g,"").trim();
        if(!name||name==="unknown"||name.includes("通知")) continue;
        // Avatar
        let avatar="";
        for(const img of item.querySelectorAll("img")){
            const s=img.getAttribute("src")||"";
            if(s.startsWith("data:")||s.includes("alicdn.net")) continue;
            if(s.includes("gw.alicdn.com")&&!s.includes("avatar")) continue;
            if(!s.startsWith("https://")) continue;
            avatar=s; break;
        }
        result.push({name:name,avatar:avatar,y:Math.round(r.y)});
    }
    return JSON.stringify(result);
}""")

convs = json.loads(convs)
print(f"Found {len(convs)} conversations")
for i,c in enumerate(convs):
    print(f"  [{i}] {c['name']} avatar={'yes' if c['avatar'] else 'no'}")

# For each conversation, click and wait for chat to load
all_msgs = []; synced=0; SYNCED=set()

for i, conv in enumerate(convs):
    name=conv["name"]; sid="user_"+name.replace(/[^\w\u4e00-\u9fa5]/g,"_"); avatar=conv.get("avatar","")
    print(f"\n--- [{i}] {name} ---")
    try:
        # Re-query items
        items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
        valid=[it for it in items if it.bounding_box() and it.bounding_box()["width"]>100]
        if i>=len(valid): print(f"  Skip"); continue
        
        # Click with retry
        valid[i].scroll_into_view_if_needed()
        time.sleep(0.5)
        valid[i].click(force=True)
        time.sleep(3)
        
        # Wait for chat content to appear (placeholder disappears)
        try:
            page.wait_for_function("""() => {
                const cm = document.querySelector('[class*="chat-main"]');
                if(!cm) return false;
                const txt = cm.innerText;
                return !txt.includes("选择") && !txt.includes("联系");
            }""", timeout=10000)
        except:
            print(f"  Chat not loaded after click, trying again...")
            valid[i].click(force=True)
            time.sleep(3)
        
        # Verify chat loaded
        chat_loaded = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if(!cm) return false;
            const txt = cm.innerText;
            return txt.length > 10 && !txt.includes("选择") && !txt.includes("联系");
        }""")
        
        if not chat_loaded:
            print(f"  Chat panel not showing messages, skip")
            continue
        
        # Extract messages - scroll the chat to load more
        # Scroll all the way up first
        for scroll_attempt in range(3):
            page.evaluate("""() => {
                const cm = document.querySelector('[class*="chat-main"]');
                if(!cm) return;
                const scrollContainer = cm.querySelector('[class*="scroll"],[class*="list"],[class*="content"]') || cm;
                scrollContainer.scrollTop = scrollContainer.scrollTop - 500;
            }""")
            time.sleep(1)
        
        # Get all visible message text from chat
        msg_texts = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if(!cm) return JSON.stringify([]);
            const allText = cm.innerText;
            // Split by newlines
            const lines = allText.split(String.fromCharCode(10)).filter(l => l.trim());
            return JSON.stringify(lines.slice(1));  // skip first line (name header)
        }""")
        msgs = json.loads(msg_texts)
        print(f"  Lines: {len(msgs)}")
        
        # Determine direction: check alignment
        msg_details = page.evaluate("""() => {
            const cm = document.querySelector('[class*="chat-main"]');
            if(!cm) return JSON.stringify([]);
            const items = cm.querySelectorAll(':scope > div > div, [class*="msg"], [class*="bubble"]');
            const result = [];
            for(const item of items){
                const r=item.getBoundingClientRect();
                if(r.width<30||r.height<15) continue;
                const t=(item.innerText||"").trim();
                if(!t||t.length<2) continue;
                result.push({text:t.substring(0,500),x:Math.round(r.x),direction:r.x>300?1:0});
            }
            return JSON.stringify(result);
        }""")
        details = json.loads(msg_details)
        print(f"  Details: {len(details)}")
        
        # Process messages (dedup by content)
        seen=set()
        for m in (details if len(details)>len(msgs) else [{"text":t,"direction":0} for t in msgs]):
            txt=m.get("text","")[:500]; dr=m.get("direction",0)
            if not txt: continue
            key=txt[:50]
            if key in seen: continue; seen.add(key)
            mid="xy_"+hashlib.md5(txt.encode()).hexdigest()[:16]+"_"+str(dr)
            if mid in SYNCED: continue; SYNCED.add(mid)
            all_msgs.append({"account_id":acc_id,"msg_id":mid,"sender_id":sid,
                "sender_name":name,"sender_avatar":avatar,"msg_type":1,
                "content":txt,"direction":dr,"item_id":"","item_title":"",
                "send_time":time.strftime("%Y-%m-%dT%H:%M:%S")})
        if len(all_msgs)>=100:
            r=api_post("/api/bot/messages/sync",{"messages":all_msgs})
            synced+=r.get("saved",0); all_msgs=[]
            print(f"  Batch saved: {r.get('saved',0)}")
    except Exception as e:
        print(f"  Error: {e}")
        import traceback; traceback.print_exc()
        continue

if all_msgs:
    r=api_post("/api/bot/messages/sync",{"messages":all_msgs})
    synced+=r.get("saved",0)
print(f"\n===== Total: {synced} =====")
browser.close(); pw.stop()
