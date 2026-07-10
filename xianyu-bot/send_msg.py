import json, sys, io, time, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

if len(sys.argv) < 4:
    print("Usage: send_msg.py <account_id> <sender_id> <content>")
    sys.exit(1)

account_id = sys.argv[1]
sender_id = sys.argv[2]
content = sys.argv[3]

BACKEND_URL = "http://localhost:8080"
PROXY_URL = "http://127.0.0.1:18780"

# 1. Fetch account from backend
req = urllib.request.Request(f"{BACKEND_URL}/api/account/list")
with urllib.request.urlopen(req, timeout=10) as r:
    accounts = json.loads(r.read().decode("utf-8"))

account = next((a for a in accounts if str(a.get("id")) == account_id), None)
if not account:
    print(f"Account {account_id} not found")
    sys.exit(1)

cookie_str = account.get("authCookie", "")
if not cookie_str:
    print("No cookie found")
    sys.exit(1)

my_nick = account.get("nickname", "")

# 2. Parse cookies
cookies = []
for item in cookie_str.split(";"):
    item = item.strip()
    if "=" not in item: continue
    n, v = item.split("=", 1)
    cookies.append({"name": n, "value": v, "domain": ".goofish.com", "path": "/"})

# 3. Find the conversation name from backend
target_name = sender_id
req2 = urllib.request.Request(f"{BACKEND_URL}/api/message/conversations?accountId={account_id}")
with urllib.request.urlopen(req2, timeout=10) as r:
    convs = json.loads(r.read().decode("utf-8"))

conv_name = None
for c in convs:
    if c.get("senderId") == sender_id:
        conv_name = c.get("senderName", "")
        break

if not conv_name:
    conv_name = sender_id.replace("user_", "").replace("_", "")
    print(f"Using name: {conv_name}")

print(f"Sending to: {conv_name}")
print(f"Content: {content[:50]}...")

# 4. Launch browser and send message
from playwright.sync_api import sync_playwright

pw = sync_playwright().start()
browser = pw.chromium.launch(
    channel="chrome",
    headless=True,
    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
)
context = browser.new_context(
    viewport={"width": 1400, "height": 900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server": PROXY_URL}
)
page = context.new_page()
context.add_cookies(cookies)
page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)

# 5. Find and click the conversation by name
found = False
items = page.query_selector_all('[class*="conversation-item"],[class*="ConvItem"],aside div[class*="item"]')
for item in items:
    box = item.bounding_box()
    if not box or box["width"] < 100: continue
    text = item.inner_text().strip()
    if conv_name in text:
        item.scroll_into_view_if_needed()
        time.sleep(0.5)
        item.click(force=True)
        time.sleep(3)
        found = True
        print(f"Clicked conversation: {conv_name}")
        break

if not found:
    print(f"Conversation '{conv_name}' not found in sidebar")
    browser.close()
    pw.stop()
    sys.exit(1)

# 6. Type and send the message
textareas = page.query_selector_all("textarea")
if not textareas:
    print("No textarea found for input")
    browser.close()
    pw.stop()
    sys.exit(1)

textarea = textareas[0]
textarea.fill(content)
time.sleep(1)

# Try to click the send button (usually nearby)
send_btn = page.query_selector('[class*="send"],[class*="Send"]')
if send_btn:
    send_btn.click()
    print("Clicked send button")
else:
    # Try pressing Enter (Ctrl+Enter might be needed)
    textarea.press("Enter")
    print("Pressed Enter to send")

time.sleep(2)
print("Message sent successfully!")
browser.close()
pw.stop()
