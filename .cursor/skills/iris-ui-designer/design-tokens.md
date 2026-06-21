# Iris Design Tokens

## CSS Variables（供 globals.css）

```css
:root {
  --iris-50: #eef2ff;
  --iris-100: #e0e7ff;
  --iris-500: #6366f1;
  --iris-600: #5b5bd6;
  --iris-700: #4f46e5;
  --surface: #ffffff;
  --background: #fafaf9;
  --text-primary: #1c1917;
  --text-secondary: #78716c;
  --success: #059669;
  --error: #dc2626;
  --accent: #d97706;
  --radius-card: 1rem;
  --radius-button: 0.75rem;
}
```

## Spacing scale

- 页面边距：`px-4 md:px-6`
- 卡片内边距：`p-6 md:p-8`
- 选项间距：`gap-3`
- 区块间距：`space-y-6`

## Typography scale

| 用途 | class |
|------|-------|
| 页面标题 | `text-2xl font-semibold tracking-tight` |
| 题干英文 | `text-lg md:text-xl font-medium leading-relaxed` |
| 选项文字 | `text-base` |
| 说明中文 | `text-sm text-stone-600` |
| 徽章 | `text-xs font-medium uppercase tracking-wide` |

## Motion

```css
@media (prefers-reduced-motion: no-preference) {
  .iris-lift:hover { transform: translateY(-1px); }
}
```
