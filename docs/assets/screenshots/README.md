# 界面截图

本目录存放 README 使用的真实界面截图。

## 重新生成

确保 Web 可访问（默认 `http://your-host.example.com:3000`），然后：

```bash
cd web
npm install
npx playwright install chromium   # 首次需要
npm run screenshots
```

可选环境变量：

| 变量 | 默认 | 说明 |
|------|------|------|
| `BASE_URL` | `http://your-host.example.com:3000` | 前端地址 |
| `SCREENSHOT_USER` | `iris_demo` | 登录账号 |
| `SCREENSHOT_PASS` | `demo1234` | 登录密码 |

## 文件清单

| 文件 | 页面 |
|------|------|
| `login.png` | 登录 / 注册 |
| `hub.png` | 练习 Hub |
| `practice-grammar.png` | 语法练习 |
| `practice-listening.png` | 听力练习 |
| `practice-writing.png` | 写作练习 |
| `chat.png` | 对话 |
| `review.png` | 错题复习 |
| `stats.png` | 学习统计 |
| `library.png` | 题库检索 |
| `vocabulary.png` | 词汇 / 生词本 |
| `practice-speaking.png` | 口语练习 + 转述 |
| `practice-pronunciation.png` | 发音实验室 |
| `settings.png` | 设置（麦克风隐私 / 转述） |
