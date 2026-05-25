# 抖音评论自动回复 - 快速开始

## 依赖

- Python 3.10+
- Playwright：`pip install playwright`
- Chromium：`playwright install chromium`

## 首次准备

1. 在 skill 目录或任务目录创建 `playwright_profile/`。
2. 首次运行发布/提取时会打开浏览器，手动登录抖音创作者中心。
3. 后续脚本会复用该登录状态。

## 回复文件

`replies.json` 推荐格式：

```json
{
  "replies": [
    {
      "user": "用户名",
      "comment": "原评论",
      "reply": "这段确实有点上头😂",
      "status": "approved"
    }
  ]
}
```

只有 `status` 为 `approved` 的回复会发布。脚本也兼容旧字段 `text`。

## 常用命令

在 skill 目录执行：

```bash
python scripts/douyin_comment_bot.py validate --base-dir .
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile --dry-run
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile
```

提取评论：

```bash
python scripts/douyin_comment_bot.py extract --base-dir . --profile-dir ./playwright_profile
```

## 安全习惯

- 先 `validate`，再 `post --dry-run`，最后才正式 `post`。
- 每条回复尽量 15-30 字，最多 50 字。
- 不回复政治、违法、色情、歧视、恶意引战、站外导流内容。
- 页面结构变化、登录失效、找不到行内回复框时停止并人工确认。
