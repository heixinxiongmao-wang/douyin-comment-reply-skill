---
name: douyin-comment-reply
description: "抖音创作者中心评论自动回复 Skill。Use when the user asks Codex/WorkBuddy to extract Douyin comments, generate human-like Chinese replies, review or approve reply candidates, post approved replies in Douyin Creator Center, optimize comment interaction quality, or maintain a Douyin comment automation bot. Covers the workflow from video/comment context reading, reply drafting, safety review, JSON handoff, Playwright posting, dry-run testing, logging, and daily learning updates."
---

# 抖音评论自动回复

帮助创作者在抖音创作者中心完成“读视频与评论 -> 生成回复 -> 审核 -> 发布 -> 复盘学习”的闭环。优先稳、像真人、不过度自动化。

## 工作流

1. 先理解视频上下文：标题、视频主题、角色关系、剧情/教程重点、评论区讨论焦点。不要只凭评论单句生成回复。
2. 提取评论：使用 `scripts/douyin_comment_bot.py extract`，输出 `comments.json`。
3. 生成回复：读取 `comments.json`，按价值筛选评论，结合 `references/` 中的风格库生成候选回复。
4. 安全审核：剔除敏感、引战、营销、AI暴露和过长回复；仅把通过审核的项写入 `replies.json`。
5. 发布回复：先 dry-run 校验，再用 `scripts/douyin_comment_bot.py post` 发布审核通过的回复。
6. 复盘学习：根据发布结果、互动效果、用户反馈更新 `references/comment_intelligence.json`、`humor_db_v4.json`、`meme_library.json`。

## 资源导航

- `scripts/douyin_comment_bot.py`：Playwright 操作层，支持 `extract`、`post`、`validate`。
- `scripts/update_trend_resources.py`：抓取微博、抖音、B站、知乎、百度、头条热榜，生成热点快照和候选梗。
- `assets/QUICKSTART.md`：给人工操作者看的快速开始。
- `references/humor_db_v4.json`：去 AI 感、幽默结构、行业回复风格、安全规则。
- `references/comment_intelligence.json`：评论筛选、互动策略、粉丝画像、趋势。
- `references/meme_library.json`：梗库与场景匹配规则。
- `references/domain_reply_playbooks.json`：游戏、二次元、梗图、笑话、电影、AI、AIGC 分领域回复策略。
- `references/reply_generation_pipeline.md`：视频理解、评论分类、领域选择、候选生成、质量检查流程。
- `references/reply_resource_schema.json`：资源库/数据库结构说明。
- `references/meme_candidates.json`：人工精选候选梗。
- `references/meme_candidates.generated.json`：热榜脚本自动生成的候选素材，必须二次审核。
- `references/reply_learning_memory.json`：真实发布后的成功/失败模式记忆。
- `references/automation_config.json`：每日学习和回复自动化配置。

只在需要对应信息时读取 reference 文件，避免把全部素材一次性塞进上下文。

## 学习与资源库更新

定期运行：

```bash
python scripts/update_trend_resources.py --top 30
```

无网络或测试时运行：

```bash
python scripts/update_trend_resources.py --offline-seed
```

脚本会生成：

- `references/trend_snapshots/*.json`：多平台热点原始信号。
- `references/meme_candidates.generated.json`：按领域粗分类的候选热点。

自动生成素材只能作为灵感。进入正式回复前，必须按视频语境、账号调性和安全规则二次筛选。

## 回复生成规则

生成前先读取 `references/reply_generation_pipeline.md`。如果评论明显属于游戏、二次元、梗图、梗笑话、电影、AI 或 AIGC 场景，再读取 `references/domain_reply_playbooks.json`。

优先回复：

- 有观点、有疑问、有二创建议、有剧情理解的评论。
- 催更、追问、连续互动、表达强烈喜爱或具体反馈的评论。
- 纯 emoji 可以轻量回应，但不要占用太多额度。

跳过：

- 单字、纯数字、纯 @、无明确语义的评论。
- 政治、违法、色情、歧视、恶意引战、明显钓鱼内容。
- 要求加微信、扫码、私信领资料、站外导流的内容。

风格要求：

- 15-30 字优先，最多 50 字；短、直接、像朋友聊天。
- 每条最多 1 个 emoji；不要每条都加。
- 不使用“亲、呢、哦、哈、希望您、感谢您、作为 AI、根据算法”等 AI 腔或客服腔。
- 回复必须贴合视频内容或评论语境；宁可少回，也不要泛泛夸赞。
- 可以玩梗，但每条最多自然融入 1 个梗，避免堆梗。
- 对同一视频的连续回复要变换句式，避免 5 条都像同一个模板。
- 对图文/图片评论，先理解图片或评论里的具体对象，再决定是否回复。

## `replies.json` 格式

脚本接受 `reply` 或 `text` 字段；推荐使用 `reply`。

```json
{
  "replies": [
    {
      "user": "评论用户名",
      "comment": "原评论内容",
      "reply": "拟发布回复",
      "status": "approved"
    }
  ]
}
```

只有 `status` 为 `approved` 的回复会被发布。生成后先运行：

```bash
python scripts/douyin_comment_bot.py validate --base-dir .
```

## 发布机制

抖音创作者中心评论回复的 DOM 交互较脆弱，发布时遵守以下约束：

1. 点击“回复”按钮时优先用真实鼠标坐标 `page.mouse.click(...)`。
2. 输入框选择回复区域附近、Y 坐标较低的 `[contenteditable=true]`，避免顶部“发新评论/自评”的大输入框。
3. 发送优先点击“取消”右侧的红色发送按钮坐标；失败时再找可见的“发送”按钮。
4. 不依赖 `Enter` 或 `Control+Enter` 提交，contenteditable 中通常只是换行。
5. 先 dry-run，不在未确认页面状态和回复数据时直接发布。

推荐命令：

```bash
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile --dry-run
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile
```

## 安全与额度

- 单日回复上限默认 25 条；单视频 1 小时内超过 5 条需提醒用户。
- 单条超过 80 字黄色预警，超过 150 字红色拒绝。
- 每次发布间隔默认 30-60 秒，避免像批量机器人。
- 回复前检查敏感词、站外导流、辱骂攻击、AI 自曝和挑拨对立。
- 出现页面结构变化、登录失效、找不到行内回复框时立即停止，要求人工确认。

## 测试

不登录抖音时也至少执行：

```bash
python scripts/douyin_comment_bot.py validate --base-dir .
python -m py_compile scripts/douyin_comment_bot.py
```

涉及真实账号发布时，先用 `--dry-run` 验证会发布哪些回复，再让用户确认是否正式发布。
