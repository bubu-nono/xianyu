/**
 * 闲鱼 QR 码生成服务
 * 使用 Playwright 打开 goofish.com -> 捕捉二维码截图
 */

import { chromium } from "playwright";
import fs from "fs";

const STATIC_DIR = "E:\\work\\xianyu\\xianyu-server\\src\\main\\resources\\static";
const TARGET_DIR = "E:\\work\\xianyu\\xianyu-server\\target\\classes\\static";
const STATUS_FILE = "E:\\work\\xianyu\\xianyu-server\\qr_status.json";
const QR_IMAGE = STATIC_DIR + "\\qr_current.png";

async function run() {
    const browser = await chromium.launch({
        headless: true,
        executablePath: "C:\\Users\\Administrator.DESKTOP-7KUH672\\AppData\\Local\\ms-playwright\\chromium-1208\\chrome-win64\\chrome.exe",
        args: ["--no-sandbox", "--proxy-server=http://127.0.0.1:18780"]
    });
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    
    await page.goto("https://www.goofish.com", { waitUntil: "networkidle", timeout: 30000 });
    
    // Click login
    const loginBtn = page.locator("a.nav-login, .login-btn, [class*=login], a:has-text(\\"请登录\\")").first();
    await loginBtn.waitFor({ state: "visible", timeout: 10000 }).catch(() => {});
    await loginBtn.click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(5000);
    
    // Screenshot the QR area or full page
    await page.screenshot({ path: QR_IMAGE });
    // Also copy to target
    fs.copyFileSync(QR_IMAGE, TARGET_DIR + "\\qr_current.png");
    
    fs.writeFileSync(STATUS_FILE, JSON.stringify({ status: "waiting_scan", isLoggedIn: false }));
    console.log("QR saved. Waiting for scan...");
    
    // Poll for login (up to 3 min)
    const deadline = Date.now() + 180000;
    while (Date.now() < deadline) {
        await page.waitForTimeout(3000);
        const cookies = await page.context().cookies();
        const hasSession = cookies.some(c => c.name.includes("sid") || c.name.includes("session") || c.name.includes("_m_user"));
        const url = page.url();
        if (hasSession || url.includes("my") || url.includes("member")) {
            const cookieStr = cookies.map(c => c.name + "=" + c.value).join("; ");
            fs.writeFileSync("E:\\work\\xianyu\\xianyu-server\\qr_cookies.txt", cookieStr);
            fs.writeFileSync(STATUS_FILE, JSON.stringify({ status: "logged_in", isLoggedIn: true }));
            console.log("Login success! Cookies saved.");
            break;
        }
        // Refresh QR every 30s
        if (Date.now() % 30000 < 3000) {
            await page.screenshot({ path: QR_IMAGE });
            fs.copyFileSync(QR_IMAGE, TARGET_DIR + "\\qr_current.png");
        }
    }
    await browser.close();
    process.exit(0);
}
run().catch(e => { console.error(e); process.exit(1); });
