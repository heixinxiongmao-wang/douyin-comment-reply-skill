"""
Fetch multi-platform trend signals and turn them into reply-resource inputs.

The script writes:
  references/trend_snapshots/YYYYMMDD-HHMMSS.json
  references/meme_candidates.generated.json

Network sources are intentionally shallow hot-list APIs. Treat their output as
signals, not as ready-to-copy jokes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_DIR = Path(__file__).resolve().parents[1]
REF_DIR = SKILL_DIR / "references"
SNAPSHOT_DIR = REF_DIR / "trend_snapshots"

PLATFORMS = {
    "weibo": "https://60s.viki.moe/v2/weibo",
    "zhihu": "https://60s.viki.moe/v2/zhihu",
    "baidu": "https://60s.viki.moe/v2/baidu/hot",
    "douyin": "https://60s.viki.moe/v2/douyin",
    "toutiao": "https://60s.viki.moe/v2/toutiao",
    "bili": "https://60s.viki.moe/v2/bili",
}

DOMAIN_KEYWORDS = {
    "game": ["游戏", "电竞", "主机", "三角洲", "原神", "明日方舟", "王者", "Steam", "任天堂", "攻略", "副本"],
    "anime": ["动漫", "番", "二次元", "漫画", "声优", "谷子", "咒术", "鬼灭", "芙莉莲", "DORO"],
    "meme": ["梗", "表情包", "抽象", "热梗", "meme", "笑", "离谱", "神评", "玩梗"],
    "movie": ["电影", "短剧", "导演", "演员", "票房", "镜头", "剧本", "影视", "预告"],
    "ai": ["AI", "人工智能", "模型", "大模型", "机器人", "智能体", "OpenAI", "豆包", "通义", "DeepSeek"],
    "aigc": ["AIGC", "AI创作", "AI视频", "AI短剧", "AI电影", "生成式", "文生图", "文生视频"],
    "creator": ["抖音", "B站", "创作者", "直播", "评论", "涨粉", "流量", "投稿"],
}

RISK_KEYWORDS = {
    "high": ["死亡", "杀", "枪毙", "色情", "赌博", "诈骗", "台独", "港独", "战争", "灾难"],
    "medium": ["争议", "侵权", "封禁", "处罚", "骂", "塌房", "撕"],
}


def fetch_json(url: str, timeout: int = 12) -> dict:
    req = Request(url, headers={"User-Agent": "douyin-comment-reply-skill/1.0"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def normalize_item(platform: str, item: dict, rank: int, captured_at: str) -> dict:
    title = str(item.get("title") or item.get("name") or item.get("word") or "").strip()
    url = str(item.get("url") or item.get("link") or "")
    heat = item.get("hot") or item.get("heat") or item.get("热度") or item.get("desc") or ""
    domains = classify_domains(title)
    risk_level, risk_notes = classify_risk(title)
    return {
        "id": f"{platform}-{captured_at.replace('-', '').replace(':', '').replace(' ', '')}-{rank}",
        "platform": platform,
        "title": title,
        "url": url,
        "captured_at": captured_at,
        "rank": rank,
        "heat": str(heat),
        "domains": domains,
        "meme_type": infer_meme_type(title),
        "usable_reply_angles": suggest_angles(title, domains),
        "risk_level": risk_level,
        "risk_notes": risk_notes,
    }


def classify_domains(title: str) -> list[str]:
    domains = []
    lower = title.lower()
    for domain, keywords in DOMAIN_KEYWORDS.items():
        if any(keyword.lower() in lower for keyword in keywords):
            domains.append(domain)
    return domains or ["social"]


def classify_risk(title: str) -> tuple[str, str]:
    for word in RISK_KEYWORDS["high"]:
        if word in title:
            return "high", f"contains high-risk keyword: {word}"
    for word in RISK_KEYWORDS["medium"]:
        if word in title:
            return "medium", f"contains medium-risk keyword: {word}"
    return "low", ""


def infer_meme_type(title: str) -> str:
    if re.search(r"吗|为什么|怎么|何时|谁", title):
        return "提问梗"
    if any(word in title for word in ["AI", "模型", "生成", "机器人"]):
        return "功能梗"
    if any(word in title for word in ["电影", "短剧", "预告"]):
        return "剧情梗"
    if any(word in title for word in ["游戏", "副本", "上分"]):
        return "战术梗"
    if any(word in title for word in ["梗", "表情", "笑"]):
        return "抽象梗"
    return "事件梗"


def suggest_angles(title: str, domains: list[str]) -> list[str]:
    angles = []
    if "game" in domains:
        angles.extend(["用副本/战术/上分比喻评论语境", "把角色行为转成游戏机制吐槽"])
    if "anime" in domains:
        angles.extend(["用角色身份回话", "把评论转成番剧下一集预告"])
    if "meme" in domains:
        angles.extend(["给画面/表情配标题", "用短反转接住抽象感"])
    if "movie" in domains:
        angles.extend(["用编剧/导演/镜头语言轻评", "把反转说成下一季伏笔"])
    if "ai" in domains or "aigc" in domains:
        angles.extend(["承认AI生成局限再转梗", "把模型bug转成角色加戏"])
    if not angles:
        angles.append("只作为热点背景，不直接套入回复")
    return list(dict.fromkeys(angles))[:4]


def build_generated_candidates(signals: list[dict]) -> dict:
    candidates = []
    for sig in signals:
        if sig["risk_level"] == "high":
            continue
        if not set(sig["domains"]) & {"game", "anime", "meme", "movie", "ai", "aigc", "creator"}:
            continue
        candidates.append(
            {
                "name": sig["title"],
                "domains": sig["domains"],
                "source": {
                    "platform": sig["platform"],
                    "url": sig["url"],
                    "captured_at": sig["captured_at"],
                    "rank": sig["rank"],
                    "heat": sig["heat"],
                },
                "reply_angles": sig["usable_reply_angles"],
                "risk_level": sig["risk_level"],
                "risk_notes": sig["risk_notes"],
                "sample_rewrites": [],
                "status": "needs_human_review"
            }
        )
    return {
        "version": "1.0",
        "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "usage": "自动生成的候选热点，只作为灵感，需要人工或模型二次审核后再进入正式梗库。",
        "candidates": candidates[:80],
    }


def load_offline_seed(captured_at: str) -> list[dict]:
    seed_titles = [
        ("douyin", "语音评论回归"),
        ("douyin", "AI侵权视频治理"),
        ("bili", "2元醒目留言"),
        ("manual", "奶龙大笑"),
        ("manual", "我的刀盾"),
        ("manual", "雪山救狐狸"),
    ]
    return [
        normalize_item(platform, {"title": title, "url": ""}, rank + 1, captured_at)
        for rank, (platform, title) in enumerate(seed_titles)
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline-seed", action="store_true", help="use built-in seed instead of network")
    parser.add_argument("--top", type=int, default=30, help="max items per platform")
    args = parser.parse_args()

    captured_at = time.strftime("%Y-%m-%d %H:%M:%S")
    signals: list[dict] = []
    errors: dict[str, str] = {}

    if args.offline_seed:
        signals = load_offline_seed(captured_at)
    else:
        for platform, url in PLATFORMS.items():
            try:
                payload = fetch_json(url)
                data = payload.get("data") or payload.get("list") or []
                if isinstance(data, dict):
                    data = data.get("list") or data.get("items") or []
                for rank, item in enumerate(data[: args.top], start=1):
                    if isinstance(item, dict):
                        normalized = normalize_item(platform, item, rank, captured_at)
                        if normalized["title"]:
                            signals.append(normalized)
            except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                errors[platform] = str(exc)

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    snapshot = {
        "captured_at": captured_at,
        "source": "offline_seed" if args.offline_seed else "60s.viki.moe",
        "errors": errors,
        "signals": signals,
    }
    snapshot_path = SNAPSHOT_DIR / f"{stamp}.json"
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    generated = build_generated_candidates(signals)
    generated_path = REF_DIR / "meme_candidates.generated.json"
    generated_path.write_text(json.dumps(generated, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"snapshot": str(snapshot_path), "generated": str(generated_path), "signals": len(signals), "errors": errors}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
