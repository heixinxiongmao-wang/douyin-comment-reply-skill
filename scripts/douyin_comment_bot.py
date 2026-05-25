"""
Douyin comment helper for WorkBuddy/Codex.

Modes:
  extract   Extract visible comments to comments.json
  validate  Validate replies.json without opening Douyin
  post      Post approved replies from replies.json, optionally dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_BASE_DIR = Path(os.environ.get("DOUYIN_REPLY_BASE_DIR", SKILL_DIR))
DEFAULT_PROFILE_DIR = Path(os.environ.get("DOUYIN_PROFILE_DIR", DEFAULT_BASE_DIR / "playwright_profile"))

SKIP_LINES = {
    "高清发布",
    "活动管理",
    "内容管理",
    "作品管理",
    "合集管理",
    "共创中心",
    "原创保护中心",
    "互动管理",
    "关注管理",
    "粉丝管理",
    "评论管理",
    "弹幕管理",
    "私信管理",
    "数据中心",
    "变现中心",
    "创作中心",
    "选择作品",
    "全部评论",
    "全部人群",
    "最新发布",
    "没有更多评论",
    "首页",
}

SENSITIVE_TERMS = {
    "政治",
    "台独",
    "港独",
    "毒品",
    "诈骗",
    "赌博",
    "色情",
    "加微信",
    "扫码",
    "私信我",
    "作为AI",
    "我是AI",
    "我是机器人",
    "根据算法",
}


def paths(base_dir: Path) -> dict[str, Path]:
    return {
        "comments": base_dir / "comments.json",
        "replies": base_dir / "replies.json",
        "log": base_dir / "reply_log.json",
    }


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def reply_text(reply: dict[str, Any]) -> str:
    return str(reply.get("reply") or reply.get("text") or "").strip()


def validate_replies(base_dir: Path) -> tuple[list[dict[str, Any]], int]:
    file_paths = paths(base_dir)
    data = load_json(file_paths["replies"], {"replies": []})
    replies = data.get("replies", [])
    if not isinstance(replies, list):
        raise ValueError("replies.json 中的 replies 必须是数组")

    errors: list[str] = []
    approved: list[dict[str, Any]] = []
    for idx, item in enumerate(replies, start=1):
        if not isinstance(item, dict):
            errors.append(f"第 {idx} 条不是对象")
            continue

        user = str(item.get("user", "")).strip()
        text = reply_text(item)
        status = str(item.get("status", "")).strip()

        if not user:
            errors.append(f"第 {idx} 条缺少 user")
        if not text:
            errors.append(f"第 {idx} 条缺少 reply/text")
        if len(text) > 150:
            errors.append(f"第 {idx} 条超过 150 字，拒绝发布")
        elif len(text) > 80:
            print(f"⚠️ 第 {idx} 条超过 80 字，建议缩短: {text[:30]}...")
        if any(term in text for term in SENSITIVE_TERMS):
            errors.append(f"第 {idx} 条包含敏感或高风险词: {text[:30]}...")
        if status == "approved" and user and text:
            approved.append(item)

    if errors:
        for err in errors:
            print(f"❌ {err}")
        return approved, 1

    print(f"✅ replies.json 校验通过，审核通过 {len(approved)}/{len(replies)} 条")
    return approved, 0


def go_to_comment_management(page) -> None:
    page.goto("https://creator.douyin.com", wait_until="networkidle", timeout=30000)
    time.sleep(2)
    page.locator("#douyin-creator-master-menu-nav-interaction").first.click(timeout=5000)
    time.sleep(1)
    page.locator("text=评论管理").first.click(timeout=5000)
    time.sleep(5)


def extract_comments(base_dir: Path, profile_dir: Path) -> int:
    print("🔍 提取评论中...")
    file_paths = paths(base_dir)

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = ctx.new_page()

        try:
            go_to_comment_management(page)
            all_text = page.inner_text("body")
            lines = [line.strip() for line in all_text.splitlines() if len(line.strip()) > 1]

            comments: list[dict[str, str]] = []
            current_video = ""
            current_publish_time = ""

            for line in lines:
                if line in SKIP_LINES:
                    continue
                if "发布于" in line:
                    current_publish_time = line
                    continue
                if len(line) > 15 and ("#" in line or not current_video):
                    current_video = line
                    continue
                if 2 <= len(line) <= 80 and "回复" not in line and "删除" not in line and "举报" not in line:
                    comments.append(
                        {
                            "video": current_video[:80],
                            "publish_time": current_publish_time,
                            "user": "",
                            "text": line,
                        }
                    )

            unique: list[dict[str, str]] = []
            seen: set[str] = set()
            for comment in comments:
                key = f"{comment['video'][:30]}|{comment['text']}"
                if key not in seen:
                    seen.add(key)
                    unique.append(comment)

            save_json(
                file_paths["comments"],
                {
                    "extract_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "total": len(unique),
                    "comments": unique,
                },
            )

            print(f"✅ 提取 {len(unique)} 条评论 -> {file_paths['comments']}")
            return len(unique)
        finally:
            ctx.close()


def click_by_mouse(page, locator, fallback_name: str) -> bool:
    if locator.count() == 0 or not locator.is_visible():
        return False
    locator.scroll_into_view_if_needed()
    time.sleep(0.3)
    box = locator.bounding_box()
    if box:
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        return True
    print(f"⚠️ {fallback_name} 无坐标，使用 locator.click 兜底")
    locator.click(timeout=3000)
    return True


def find_reply_box(page, min_y: int = 200):
    boxes = page.locator("[contenteditable=true]").all()
    candidates = []
    for box in boxes:
        bb = box.bounding_box()
        if bb and bb["y"] > min_y:
            candidates.append((bb["y"], box, bb))
    if not candidates:
        return None, None
    _, selected, selected_box = max(candidates, key=lambda item: item[0])
    return selected, selected_box


def click_send_near_cancel(page) -> bool:
    cancel = page.locator("text=取消").last
    if cancel.count() > 0 and cancel.is_visible():
        box = cancel.bounding_box()
        if box:
            page.mouse.click(box["x"] + box["width"] + 34, box["y"] + box["height"] / 2)
            return True

    sends = page.locator("text=发送").all()
    for send in reversed(sends):
        if send.is_visible():
            return click_by_mouse(page, send, "发送按钮")
    return False


def post_replies(base_dir: Path, profile_dir: Path, dry_run: bool, delay_min: int, delay_max: int) -> int:
    approved, exit_code = validate_replies(base_dir)
    if exit_code:
        return 0
    if not approved:
        print("⚠️ 没有 status=approved 的待发布回复")
        return 0

    print(f"📤 准备发布 {len(approved)} 条回复")
    for item in approved:
        print(f"  - [{item.get('user', '')}] {reply_text(item)}")

    if dry_run:
        print("🧪 dry-run 模式：仅校验和展示，不打开抖音发布")
        return 0

    file_paths = paths(base_dir)
    log = load_json(file_paths["log"], {"history": [], "daily_count": 0})
    posted = 0

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = ctx.new_page()

        try:
            go_to_comment_management(page)

            for item in approved:
                user = str(item.get("user", "")).strip()
                text = reply_text(item)
                try:
                    user_elem = page.locator(f"text={user}").first
                    if user_elem.count() == 0:
                        print(f"⚠️ 找不到用户: {user}")
                        continue

                    user_elem.scroll_into_view_if_needed()
                    time.sleep(0.5)

                    parent = user_elem.locator("..")
                    reply_btn = parent.locator("text=回复").first
                    if reply_btn.count() == 0:
                        reply_btn = parent.locator("..").locator("text=回复").first
                    if not click_by_mouse(page, reply_btn, "回复按钮"):
                        print(f"⚠️ 找不到回复按钮: {user}")
                        continue

                    time.sleep(1.5)
                    reply_box, box = find_reply_box(page)
                    if not reply_box or not box:
                        print(f"⚠️ 找不到行内回复框: {user}")
                        continue

                    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    time.sleep(0.3)
                    page.keyboard.type(text, delay=20)
                    time.sleep(0.5)

                    if not click_send_near_cancel(page):
                        print(f"⚠️ 找不到发送按钮: {user}")
                        continue

                    posted += 1
                    log.setdefault("history", []).append(
                        {
                            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "user": user,
                            "reply": text,
                            "status": "posted",
                        }
                    )
                    log["daily_count"] = int(log.get("daily_count", 0)) + 1
                    log["last_date"] = time.strftime("%Y-%m-%d")
                    save_json(file_paths["log"], log)

                    print(f"✅ [{user}] {text}")
                    delay = random.randint(delay_min, delay_max)
                    print(f"⏳ 等待 {delay} 秒...")
                    time.sleep(delay)
                except PlaywrightTimeoutError as exc:
                    print(f"❌ 页面超时 [{user}]: {exc}")
                except Exception as exc:
                    print(f"❌ 发布失败 [{user}]: {exc}")
        finally:
            ctx.close()

    print(f"✅ 发布完成: {posted}/{len(approved)} 条")
    return posted


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Douyin comment reply helper")
    parser.add_argument("mode", choices=["extract", "validate", "post"], nargs="?", default="validate")
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR, help="comments/replies/log 所在目录")
    parser.add_argument("--profile-dir", type=Path, default=DEFAULT_PROFILE_DIR, help="Playwright 持久化登录目录")
    parser.add_argument("--dry-run", action="store_true", help="只校验和展示，不发布")
    parser.add_argument("--delay-min", type=int, default=30, help="发布间隔下限秒数")
    parser.add_argument("--delay-max", type=int, default=60, help="发布间隔上限秒数")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    base_dir = args.base_dir.resolve()
    profile_dir = args.profile_dir.resolve()

    if args.delay_min > args.delay_max:
        print("❌ --delay-min 不能大于 --delay-max")
        return 2

    if args.mode == "validate":
        _, exit_code = validate_replies(base_dir)
        return exit_code
    if args.mode == "extract":
        extract_comments(base_dir, profile_dir)
        return 0
    if args.mode == "post":
        post_replies(base_dir, profile_dir, args.dry_run, args.delay_min, args.delay_max)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
