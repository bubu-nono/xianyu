import json, time, sys
PROXY_URL = "http://127.0.0.1:18780"

# Get account
import urllib.request
req = urllib.request.Request("http://localhost:8080/api/account/list")
with urllib.request.urlopen(req, timeout=10) as r:
    accs = json.loads(r.read().decode("utf-8"))
acc = next((a for a in accs if a.get("status") == 1 and a.get("authCookie")), None)
if not acc: raise Exception("no account")
cookie_str = acc["authCookie"]

cookies = []
for item in cookie_str.split(";"):
    item = item.strip()
    if "=" not in item: continue
    n, v = item.split("=", 1)
    cookies.append({"name": n, "value": v, "domain": ".goofish.com", "path": "/"})

print(f"Account: {acc['nickname']} (ID: {acc['id']})")

from playwright.sync_api import sync_playwright
pw = sync_playwright().start()
browser = pw.chromium.launch(channel="chrome", headless=False,
    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
context = browser.new_context(viewport={"width": 1400, "height": 900},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    proxy={"server": PROXY_URL})
page = context.new_page()
context.add_cookies(cookies)

page.goto("https://www.goofish.com/im", wait_until="domcontentloaded", timeout=60000)
time.sleep(5)
page.wait_for_load_state("networkidle", timeout=30000)
time.sleep(3)

# Extract ALL image src attributes with positions
imgs = page.evaluate("""() => {
    const result = [];
    const allImgs = document.querySelectorAll("img");
    for (const img of allImgs) {
        const r = img.getBoundingClientRect();
        const src = img.getAttribute("src") || "";
        const alt = img.getAttribute("alt") || "";
        if (r.width > 0 && r.height > 0) {
            result.push({
                src: src.substring(0, 150),
                alt: alt.substring(0, 40),
                w: Math.round(r.width),
                h: Math.round(r.height),
                x: Math.round(r.x),
                y: Math.round(r.y)
            });
        }
    }
    return JSON.stringify(result);
}""")

imgs = json.loads(imgs)
print(f"\n=== All images ({len(imgs)}) ===")
for img in imgs:
    print(f"  x={img['x']:4d} y={img['y']:4d} {img['w']:2d}x{img['h']:2d} | {img['src'][:100]}")

page.screenshot(path="xianyu-bot/im_avatars.png")
print("\nScreenshot saved")

browser.close()
pw.stop()
