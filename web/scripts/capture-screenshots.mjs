/**
 * 截取 Iris Web 界面截图 → docs/assets/screenshots/
 * 用法（在 web 目录）: node scripts/capture-screenshots.mjs
 */
import { chromium } from "playwright";
import { mkdir } from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(ROOT, "docs", "assets", "screenshots");
const BASE = process.env.BASE_URL || "http://192.168.0.105:3000";
const HANDLE = process.env.SCREENSHOT_USER || "iris_demo";
const PASSWORD = process.env.SCREENSHOT_PASS || "demo1234";

async function shot(page, name) {
  await page.screenshot({ path: path.join(OUT, `${name}.png`) });
  console.log("  ✓", name + ".png");
}

async function ensureLoggedIn(page) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.waitForTimeout(800);
  if (page.url().includes("/practice")) return;

  await page.locator('input[autocomplete="username"]').fill(HANDLE);
  await page.locator('input[type="password"]').fill(PASSWORD);
  const registerLink = page.getByRole("button", { name: "没有账号？注册" });
  if (await registerLink.isVisible()) {
    await registerLink.click();
    await page.locator('input[autocomplete="username"]').fill(HANDLE);
    await page.locator('input[type="password"]').fill(PASSWORD);
  }
  await page.locator('button[type="submit"]').click();
  try {
    await page.waitForURL(/\/practice/, { timeout: 12000 });
  } catch {
    await page.goto(`${BASE}/login`);
    await page.locator('input[autocomplete="username"]').fill(HANDLE);
    await page.locator('input[type="password"]').fill(PASSWORD);
    const loginLink = page.getByRole("button", { name: "已有账号？登录" });
    if (await loginLink.isVisible()) await loginLink.click();
    await page.locator('button[type="submit"]').click();
    await page.waitForURL(/\/practice/, { timeout: 12000 });
  }
  await page.waitForTimeout(1200);
}

async function capturePractice(page, skill) {
  await page.goto(`${BASE}/practice/${skill}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  const startBtn = page.getByRole("button", { name: "开始练习" });
  if (await startBtn.isVisible()) {
    await startBtn.click();
    try {
      await page.getByRole("button", { name: /提交答案|提交作文/ }).waitFor({ timeout: 90000 });
      await page.waitForTimeout(1500);
    } catch {
      console.warn(`  ⚠ practice-${skill}: 出题超时`);
    }
  }
  await shot(page, `practice-${skill}`);
}

async function main() {
  await mkdir(OUT, { recursive: true });
  console.log("Base:", BASE, "\nOut:", OUT);

  const browser = await chromium.launch({ headless: true });
  const page = await (await browser.newContext({
    viewport: { width: 1280, height: 800 },
    deviceScaleFactor: 2,
  })).newPage();

  console.log("\n[1] login");
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  await shot(page, "login");

  console.log("\n[2] hub");
  await ensureLoggedIn(page);
  await shot(page, "hub");

  console.log("\n[3] pages");
  for (const [name, route] of [
    ["stats", "/stats"],
    ["library", "/library"],
    ["chat", "/chat"],
    ["review", "/review"],
  ]) {
    await page.goto(`${BASE}${route}`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1500);
    await shot(page, name);
  }

  console.log("\n[4] practice");
  for (const skill of ["grammar", "reading", "listening", "writing"]) {
    await capturePractice(page, skill);
  }

  await browser.close();
  console.log("\nDone.");
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
