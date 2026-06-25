/**
 * 截取 Iris Web 界面截图 → docs/assets/screenshots/
 * 用法（在 web 目录）: npm run screenshots
 * 需先启动 API (8000) + Web (3000)，账号默认 iris_demo / demo1234
 */
import { chromium } from "playwright";
import { mkdir } from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(ROOT, "docs", "assets", "screenshots");
const BASE = process.env.BASE_URL || "http://localhost:3000";
const API = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const ONLY = process.argv
  .find((a) => a.startsWith("--only="))
  ?.slice(7)
  ?.split(",")
  .filter(Boolean);

function want(section) {
  return !ONLY || ONLY.includes(section);
}
const HANDLE = process.env.SCREENSHOT_USER || "iris_demo";
const PASS = process.env.SCREENSHOT_PASS || "demo1234";

/** 逻辑视口；输出像素 = 视口 × SCREENSHOT_SCALE（默认 1 → 1280×800） */
const VIEWPORT = { width: 1280, height: 800 };
const SCREENSHOT_SCALE = Number(process.env.SCREENSHOT_SCALE || "1");

async function ensureApiUser() {
  for (const path of ["/api/auth/register", "/api/auth/login"]) {
    try {
      const res = await fetch(`${API}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ handle: HANDLE, password: PASS }),
      });
      if (res.ok || res.status === 409) return;
    } catch {
      /* API not ready yet */
    }
  }
}

async function preparePage(page) {
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.addStyleTag({
    content: `
      *, *::before, *::after {
        animation-duration: 0s !important;
        animation-delay: 0s !important;
        transition-duration: 0s !important;
      }
    `,
  });
  await page.waitForTimeout(200);
}

async function shot(page, name) {
  await preparePage(page);
  const outPath = path.join(OUT, `${name}.png`);
  await page.screenshot({
    path: outPath,
    type: "png",
    fullPage: false,
    clip: { x: 0, y: 0, width: VIEWPORT.width, height: VIEWPORT.height },
  });
  console.log("  ✓", `${name}.png`, `(${VIEWPORT.width * SCREENSHOT_SCALE}×${VIEWPORT.height * SCREENSHOT_SCALE})`);
}

async function ensureLoggedIn(page) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.waitForTimeout(600);
  if (page.url().includes("/practice")) return;

  await page.locator('input[autocomplete="username"]').fill(HANDLE);
  await page.locator('input[type="password"]').fill(PASS);
  const registerLink = page.getByRole("button", { name: "没有账号？注册" });
  if (await registerLink.isVisible()) {
    await registerLink.click();
    await page.locator('input[autocomplete="username"]').fill(HANDLE);
    await page.locator('input[type="password"]').fill(PASS);
  }
  await page.locator('form button[type="submit"]').click();
  try {
    await page.waitForURL(/\/practice/, { timeout: 20000 });
  } catch {
    await page.goto(`${BASE}/login`);
    await page.locator('input[autocomplete="username"]').fill(HANDLE);
    await page.locator('input[type="password"]').fill(PASS);
    const loginLink = page.getByRole("button", { name: "已有账号？登录" });
    if (await loginLink.isVisible()) await loginLink.click();
    await page.locator('form button[type="submit"]').click();
    await page.waitForURL(/\/practice/, { timeout: 20000 });
  }
  await page.waitForTimeout(800);
}

async function capturePractice(page, skill) {
  await page.goto(`${BASE}/practice/${skill}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  const startBtn = page.getByRole("button", { name: "开始练习" });
  if (await startBtn.isVisible()) {
    await startBtn.click();
    try {
      await page
        .getByRole("button", { name: /提交答案|提交作文|提交听写/ })
        .waitFor({ timeout: 90000 });
      await page.waitForTimeout(1200);
    } catch {
      console.warn(`  ⚠ practice-${skill}: 出题超时，截取当前页`);
      await page.waitForTimeout(800);
    }
  }
  await shot(page, `practice-${skill}`);
}

async function captureListeningHub(page) {
  await page.goto(`${BASE}/practice/listening`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  await shot(page, "practice-listening");
}

async function captureVocabularyDecks(page) {
  await page.goto(`${BASE}/vocabulary`, { waitUntil: "networkidle" });
  await page.waitForTimeout(800);
  const decksTab = page.getByRole("button", { name: /公共词库/ });
  if (await decksTab.isVisible()) {
    await decksTab.click();
    await page.waitForTimeout(1200);
  }
  await shot(page, "vocabulary");
}

async function main() {
  await mkdir(OUT, { recursive: true });
  console.log("Base:", BASE, "\nAPI:", API, "\nOut:", OUT);
  await ensureApiUser();

  const browser = await chromium.launch({ headless: true });
  const page = await (
    await browser.newContext({
      viewport: VIEWPORT,
      deviceScaleFactor: SCREENSHOT_SCALE,
    })
  ).newPage();

  console.log("\n[1] login");
  if (want("login")) {
    await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
    await page.waitForTimeout(800);
    await shot(page, "login");
  }

  if (want("hub") || ONLY) {
    console.log("\n[2] hub");
    await ensureLoggedIn(page);
    if (want("hub")) await shot(page, "hub");
  }

  if (want("discover") || want("library") || want("review") || want("chat") || want("stats") || want("settings")) {
    console.log("\n[3] nav pages");
    for (const [name, route] of [
      ["discover", "/discover"],
      ["library", "/library"],
      ["review", "/review"],
      ["chat", "/chat"],
      ["stats", "/stats"],
      ["settings", "/settings"],
    ]) {
      if (!want(name)) continue;
      await page.goto(`${BASE}${route}`, { waitUntil: "networkidle" });
      await page.waitForTimeout(1500);
      await shot(page, name);
    }
  }

  if (want("vocabulary")) {
    console.log("\n[4] vocabulary");
    await captureVocabularyDecks(page);
  }

  if (want("practice-speaking") || want("practice-pronunciation")) {
    console.log("\n[5] speaking & pronunciation");
    for (const [name, route] of [
      ["practice-speaking", "/practice/speaking"],
      ["practice-pronunciation", "/practice/pronunciation"],
    ]) {
      if (!want(name)) continue;
      await page.goto(`${BASE}${route}`, { waitUntil: "networkidle" });
      await page.waitForTimeout(1500);
      await shot(page, name);
    }
  }

  if (want("practice-listening")) {
    console.log("\n[6] listening hub");
    await captureListeningHub(page);
  }

  if (want("grammar") || want("reading") || want("writing")) {
    console.log("\n[7] practice sessions");
    for (const skill of ["grammar", "reading", "writing"]) {
      if (!want(skill)) continue;
      await capturePractice(page, skill);
    }
  }

  await browser.close();
  console.log("\nDone.");
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
