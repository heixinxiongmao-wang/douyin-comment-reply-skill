# 功能模块说明

## 1. 视频与评论理解模块

目标：生成回复前先理解视频上下文和评论区讨论焦点。

输入：
- 视频标题、主题、角色关系、剧情/教程重点
- 评论区文本、用户追问、催更、反馈和争议点

输出：
- 当前视频的互动语境
- 值得回复的评论列表
- 不建议回复的评论列表

关键规则：
- 不只凭标题回复。
- 不对无语义、钓鱼、敏感、站外导流评论生成回复。

## 2. 评论提取模块

脚本：`scripts/douyin_comment_bot.py extract`

目标：打开抖音创作者中心评论管理页，提取当前可见评论并写入 `comments.json`。

输出格式：

```json
{
  "extract_time": "2026-05-25 10:00:00",
  "total": 10,
  "comments": []
}
```

改进方向：
- 默认路径改为 skill 自身目录或用户传入的 `--base-dir`，不再硬编码旧任务目录。
- 登录态由 `--profile-dir` 控制，便于不同账号/环境复用。

## 3. 回复生成模块

依赖参考库：
- `references/humor_db_v4.json`
- `references/comment_intelligence.json`
- `references/meme_library.json`
- `references/domain_reply_playbooks.json`
- `references/reply_generation_pipeline.md`
- `references/meme_candidates.json`
- `references/meme_candidates.generated.json`

目标：为高价值评论生成短、自然、贴视频语境的中文回复。

风格：
- 15-30 字优先，最多 50 字。
- 朋友聊天感，不客服腔，不 AI 腔。
- 每条最多自然融入 1 个梗。

典型场景：
- 催更：进度可视化、反向互动、内容预告。
- 夸赞：接住情绪，不机械感谢。
- 质疑：承认限制或幽默化解，不辩架。
- 深度评论：补充观点，引导继续讨论。

## 4. 安全审核模块

脚本：`scripts/douyin_comment_bot.py validate`

目标：在发布前检查 `replies.json`，只允许安全且状态为 `approved` 的回复进入发布流程。

检查项：
- 是否缺少 `user`
- 是否缺少 `reply` 或兼容字段 `text`
- 是否超过长度阈值
- 是否包含政治、违法、色情、歧视、站外导流、AI 自曝等高风险词

输出：
- 校验通过数量
- 具体错误列表

## 5. 回复发布模块

脚本：`scripts/douyin_comment_bot.py post`

目标：读取 `replies.json` 中 `status=approved` 的回复，进入抖音创作者中心逐条发布。

关键 DOM 策略：
- 点击回复按钮时优先使用真实鼠标坐标。
- 输入框选择 Y 坐标较低的 `[contenteditable=true]`，避免误填顶部自评框。
- 发送优先点击“取消”按钮右侧的红色发送按钮。
- 不依赖 Enter 或 Control+Enter 提交。

安全机制：
- 支持 `--dry-run`，只展示将发布的内容，不打开抖音发布。
- 发布间隔默认 30-60 秒。
- 找不到用户、回复按钮、行内输入框、发送按钮时跳过并记录提示。

## 6. 日志与复盘模块

文件：`reply_log.json`

目标：记录已发布回复，便于复盘互动效果和避免重复操作。

记录字段：
- 时间
- 用户
- 回复内容
- 发布状态
- 当日计数

## 7. 自我学习模块

配置：`references/automation_config.json`
脚本：`scripts/update_trend_resources.py`

目标：通过每日学习更新评论策略、梗库和粉丝画像。

现有配置：
- 每日 8:00 学习管道
- 每日 10:00 回复管道
- 参考库更新：趋势、回复模板、翻车案例、日报

新增能力：
- 抓取微博、抖音、B站、知乎、百度、头条热榜。
- 生成 `references/trend_snapshots/*.json` 原始热点快照。
- 生成 `references/meme_candidates.generated.json` 候选热点梗。
- 按游戏、二次元、梗图、梗笑话、电影、AI、AIGC等领域粗分类。
- 把真实发布测试中的成功/失败模式写入 `references/reply_learning_memory.json`。

建议实际使用时保留人工审核环节，不建议完全无人值守发布。

## 8. 快速开始模块

文档：`assets/QUICKSTART.md`

目标：给操作者提供最短路径：

1. 准备 Playwright 和浏览器。
2. 登录抖音创作者中心。
3. 生成或放置 `replies.json`。
4. 先 `validate`。
5. 再 `post --dry-run`。
6. 最后正式 `post`。

## 本次改进摘要

- 修复原 `SKILL.md` 中文乱码问题。
- 精简 skill 说明，强化触发描述和资源导航。
- 增加 `validate` 模式，支持离线测试回复数据。
- 增加 `--dry-run`，降低误发风险。
- 移除脚本里的旧任务硬编码路径。
- 兼容 `reply` 和旧版 `text` 字段。
- 修复 Windows 带 BOM JSON 读取失败问题。
- 修复 Windows 控制台输出 emoji 可能报编码错的问题。
- 修复原脚本回复按钮可能被点击两次的问题。
- 明确行内回复框选择、发送按钮点击和失败停止规则。
