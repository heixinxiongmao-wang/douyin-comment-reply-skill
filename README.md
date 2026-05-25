# Douyin Comment Reply Skill

面向抖音创作者中心的评论回复 Skill：帮助 AI Agent 完成评论提取、视频语境理解、候选回复生成、安全审核、dry-run 预览、自动发布和复盘学习。

这个项目的目标不是“批量刷评论”，而是让创作者在已有评论互动工作流里更稳地处理高价值评论：少发、准发、像真人、有语境。

## 功能概览

- **评论提取**：通过 Playwright 打开抖音创作者中心评论管理页，提取作品评论。
- **视频语境理解**：回复前先理解视频主题、角色关系、剧情/教程重点和评论区焦点。
- **分领域回复策略**：重点覆盖游戏、二次元、梗图、梗笑话、电影、AI、AIGC。
- **热点学习资源库**：抓取微博、抖音、B站、知乎、百度、头条热榜，生成候选梗和热点快照。
- **安全审核**：过滤敏感、引战、站外导流、AI 自曝、过长回复等风险。
- **dry-run 发布预览**：正式发布前先校验 `replies.json` 并展示待发布内容。
- **自动发布**：使用真实鼠标坐标处理抖音创作者中心较脆弱的行内回复框。
- **复盘学习**：记录成功/失败模式，持续优化账号回复风格。

## 目录结构

```text
douyin-comment-reply/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── assets/
│   └── QUICKSTART.md
├── scripts/
│   ├── douyin_comment_bot.py
│   └── update_trend_resources.py
└── references/
    ├── automation_config.json
    ├── comment_intelligence.json
    ├── domain_reply_playbooks.json
    ├── humor_db_v4.json
    ├── meme_candidates.json
    ├── meme_candidates.generated.json
    ├── meme_library.json
    ├── reply_generation_pipeline.md
    ├── reply_learning_memory.json
    ├── reply_resource_schema.json
    └── trend_snapshots/
```

## 快速开始

安装依赖：

```bash
pip install playwright
playwright install chromium
```

准备 `replies.json`：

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

先校验：

```bash
python scripts/douyin_comment_bot.py validate --base-dir .
```

再 dry-run：

```bash
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile --dry-run
```

确认无误后再正式发布：

```bash
python scripts/douyin_comment_bot.py post --base-dir . --profile-dir ./playwright_profile
```

更新热点资源：

```bash
python scripts/update_trend_resources.py --top 30
```

无网络测试：

```bash
python scripts/update_trend_resources.py --offline-seed
```

## 回复生成逻辑

回复不是直接套模板。推荐流程：

1. 建立 `video_context`：视频主题、角色、剧情关系、评论区焦点。
2. 给评论分类：高价值、玩梗、提问、催更、安全负面、跳过。
3. 选择领域策略：游戏、二次元、梗图、笑话、电影、AI、AIGC。
4. 从热点/梗库里取“灵感”，而不是复制热梗。
5. 为每条评论生成 2-3 个候选。
6. 安全审核后，只把选中的写入 `replies.json`。

详细规则见：

- `references/reply_generation_pipeline.md`
- `references/domain_reply_playbooks.json`
- `references/reply_resource_schema.json`

## 安全原则

- 不建议无人值守批量发布。
- 不回复政治、违法、色情、歧视、暴力威胁、站外导流内容。
- 单条回复优先 15-30 字，最多 50 字。
- 每条最多 1 个 emoji。
- 不使用“作为 AI”“根据算法”等 AI 自曝措辞。
- 热榜素材必须二次审核后才能进入正式回复。

## 适用场景

- AIGC / AI 短剧账号评论互动
- 二次元角色 IP 评论区运营
- 游戏、梗图、短剧、电影化内容的轻量互动
- 创作者每日评论筛选和回复辅助
- 评论回复策略库沉淀和复盘

## 不适用场景

- 垃圾评论、刷屏、引流或站外营销
- 绕过平台风控或批量骚扰用户
- 对敏感事件、灾难事件、政治议题玩梗
- 未经人工确认的大规模自动发布

## 免责声明

本项目仅用于创作者合规管理自己账号下的评论互动。使用者应遵守抖音平台规则、当地法律法规和内容安全要求。项目不提供、也不鼓励任何刷量、骚扰、规避平台风控、批量营销或其他滥用行为。

## License

MIT
