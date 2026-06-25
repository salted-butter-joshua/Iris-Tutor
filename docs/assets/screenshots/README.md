# 界面截图

本目录存放 README 使用的真实界面截图。

## 重新生成

确保 **API** (`http://localhost:8000`) 与 **Web** (`http://localhost:3000`) 已启动，然后：

```bash
# 终端 1 — 后端（Mock LLM 即可截图，无需 API key）
set TUTOR_USE_LLM=0
uvicorn tutor.api.main:app --port 8000

# 终端 2 — 前端
cd web && npm run dev

# 终端 3 — 截图（前端需指向本机 API：NEXT_PUBLIC_API_URL=http://127.0.0.1:8000）
cd web
npm install
npx playwright install chromium   # 首次需要
npm run screenshots
# 仅重截部分页面：node scripts/capture-screenshots.mjs --only=grammar,reading,writing
```

可选环境变量：

| 变量 | 默认 | 说明 |
|------|------|------|
| `BASE_URL` | `http://localhost:3000` | 前端地址 |
| `SCREENSHOT_USER` | `iris_demo` | 登录账号 |
| `SCREENSHOT_PASS` | `demo1234` | 登录密码 |
| `API_URL` | `http://127.0.0.1:8000` | 后端地址（预注册截图账号） |
| `SCREENSHOT_SCALE` | `1` | 设备像素比；`1` → 1280×800，`2` → 2560×1600 |

所有截图固定视口 **1280×800**（16:10），仅截取首屏、不滚动拼长图。

## 文件清单

| 文件 | 页面 |
|------|------|
| `login.png` | 登录 / 注册 |
| `hub.png` | 练习 Hub（听说读写 + 词汇 + 发音） |
| `practice-grammar.png` | 语法练习 |
| `practice-listening.png` | 听力（语料 + 模式选择） |
| `practice-reading.png` | 阅读练习 |
| `practice-writing.png` | 写作练习 |
| `practice-speaking.png` | 口语对话 |
| `practice-pronunciation.png` | 发音实验室 |
| `discover.png` | Discover 周榜与筛选 |
| `vocabulary.png` | 词汇 · 公共词库 |
| `library.png` | 题库检索 |
| `review.png` | 错题复习 |
| `chat.png` | 与 Iris 对话 |
| `stats.png` | 学习统计 |
| `settings.png` | 设置 |
