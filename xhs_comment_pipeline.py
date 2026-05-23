"""
小红书评论一体化发布流水线
用法：
  python xhs_comment_pipeline.py -k "关键词1|关键词2" -c "评论内容" [--max 25] [--dry-run]
  python xhs_comment_pipeline.py --feed-id ID --xsec TOKEN -c "评论内容"
  python xhs_comment_pipeline.py --verify -k "关键词" --max 10

或作为库导入：
  from xhs_comment_pipeline import search_and_comment
  search_and_comment(keywords=["保研求助"], content="评论", max_comments=25)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from typing import Any

if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# If cdp_publish etc. are installed via pip, no path hack needed.
# Otherwise set env var XHS_SCRIPTS_DIR to the scripts package directory.
_scripts_dir = os.environ.get("XHS_SCRIPTS_DIR", "")
if _scripts_dir:
    sys.path.insert(0, _scripts_dir)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
DEFAULT_MAX_COMMENTS = 25
DEFAULT_DELAY_SECONDS = 35

DEFAULT_REQUIRE_KEYWORDS = [
    "保研", "夏令营", "预推免", "推免", "九推", "入营",
]
DEFAULT_EXCLUDE_KEYWORDS = [
    "官方", "机构", "vip", "课程", "报名费", "付费", "咨询",
]

STATE_FILE = os.path.join(os.path.dirname(__file__), ".xhs_comment_state.json")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _parse_time_rank(corner_tags: list[dict] | None) -> int:
    """Score feed recency from cornerTagInfo. Higher = newer."""
    if not corner_tags:
        return 0
    for tag in corner_tags:
        text = tag.get("text", "")
        if not text:
            continue
        if "刚刚" in text:
            return 1000
        m = re.search(r'(\d+)\s*分钟前', text)
        if m:
            return 900 - int(m.group(1))
        m = re.search(r'(\d+)\s*小时前', text)
        if m:
            return 800 - int(m.group(1))
        m = re.search(r'(\d+)\s*天前', text)
        if m:
            return 700 - int(m.group(1))
        m = re.match(r'^(\d{2})-(\d{2})$', text)
        if m:
            return 500 - (int(m.group(1)) * 31 + int(m.group(2))) / 10
    return 0


def _is_relevant(
    feed: dict,
    require: list[str] | None = None,
    exclude: list[str] | None = None,
) -> bool:
    """Check if a feed matches relevance criteria."""
    title = (feed.get("noteCard", {}).get("displayTitle", "") or "").strip()
    if not title:
        return False

    require = require or DEFAULT_REQUIRE_KEYWORDS
    exclude = exclude or DEFAULT_EXCLUDE_KEYWORDS

    if not any(kw in title for kw in require):
        return False
    title_lower = title.lower()
    if any(kw in title_lower for kw in exclude):
        return False
    return True


def _load_state() -> set[str]:
    """Load set of already-commented feed IDs."""
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as fh:
            return set(json.load(fh))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def _save_state(commented_ids: set[str]) -> None:
    """Save set of commented feed IDs."""
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(sorted(commented_ids), fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Pipeline result
# ---------------------------------------------------------------------------
@dataclass
class CommentResult:
    total_searched: int = 0
    total_relevant: int = 0
    total_targeted: int = 0
    success: int = 0
    failed: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Core pipeline
# ---------------------------------------------------------------------------
def search_and_comment(
    keywords: list[str],
    content: str,
    max_comments: int = DEFAULT_MAX_COMMENTS,
    delay_seconds: int = DEFAULT_DELAY_SECONDS,
    dry_run: bool = False,
    no_exclude: bool = False,
    port: int = 9222,
    account: str | None = None,
    on_progress: object = None,
) -> CommentResult:
    """
    Search posts by keywords and post comments.

    Args:
        keywords: List of search keywords.
        content: Comment text to post.
        max_comments: Max number of comments to post.
        delay_seconds: Seconds between each comment.
        dry_run: If True, only preview targets without posting.
        no_exclude: If True, skip relevance filtering.
        port: Chrome DevTools Protocol port.
        account: XHS account name.
        on_progress: Optional callback fn(index, total, status, message).

    Returns:
        CommentResult with counts.
    """
    from cdp_publish import XiaohongshuPublisher

    result = CommentResult()
    require = None if no_exclude else DEFAULT_REQUIRE_KEYWORDS
    exclude = None if no_exclude else DEFAULT_EXCLUDE_KEYWORDS

    # Load already-commented IDs to avoid duplicates
    commented_ids = _load_state()

    p = XiaohongshuPublisher(host="127.0.0.1", port=port, account_name=account)
    p.connect()

    # Check login
    try:
        logged_in = p.check_home_login()
    except Exception:
        logged_in = False
    if not logged_in:
        print("[pipeline] 未登录，请先执行 xhs login --cdp")
        p.disconnect()
        result.errors.append("NOT_LOGGED_IN")
        return result

    # --- Phase 1: Search ---
    print(f"[pipeline] Searching {len(keywords)} keywords: {keywords}")
    all_feeds: list[dict] = []
    seen_ids: set[str] = set()

    for kw in keywords:
        try:
            search_result = p.search_feeds(keyword=kw)
            feeds = search_result.get("feeds", [])
            recommended = search_result.get("recommended_keywords", [])
            if recommended:
                print(f"  [{kw}] recommended: {recommended[:5]}")
            print(f"  [{kw}] found {len(feeds)} feeds")
            for f in feeds:
                fid = f.get("id", "")
                if fid and fid not in seen_ids:
                    seen_ids.add(fid)
                    all_feeds.append(f)
        except Exception as e:
            print(f"  [{kw}] search error: {e}")
            result.errors.append(f"search:{kw}:{e}")

    result.total_searched = len(all_feeds)
    print(f"[pipeline] Total unique feeds: {len(all_feeds)}")

    # --- Phase 2: Filter & Sort ---
    if no_exclude:
        relevant = list(all_feeds)
    else:
        relevant = [f for f in all_feeds if _is_relevant(f, require, exclude)]
    result.total_relevant = len(relevant)
    print(f"[pipeline] Relevant (after filter): {len(relevant)}")

    # Remove already-commented
    fresh = [f for f in relevant if f.get("id", "") not in commented_ids]
    skipped_already = len(relevant) - len(fresh)
    if skipped_already:
        print(f"[pipeline] Skipping {skipped_already} already-commented posts")

    # Sort by recency
    fresh.sort(
        key=lambda f: _parse_time_rank(
            f.get("noteCard", {}).get("cornerTagInfo", [])
        ),
        reverse=True,
    )

    target = fresh[:max_comments]
    result.total_targeted = len(target)

    # --- Phase 3: Preview ---
    print(f"\n=== Targeting {len(target)} feeds ===")
    for i, f in enumerate(target):
        nc = f.get("noteCard", {})
        title = nc.get("displayTitle", "")
        author = nc.get("user", {}).get("nickname", "")
        tags = nc.get("cornerTagInfo", [])
        time_str = tags[0].get("text", "") if tags else ""
        fid = f.get("id", "")[:20]
        print(f"  [{i+1}] {title[:50]} | by {author} | {time_str} | {fid}")

    if dry_run:
        print(f"\n[DRY RUN] Would post {len(target)} comments. No action taken.")
        p.disconnect()
        return result

    # --- Phase 4: Post ---
    print(f"\n--- Posting comments (delay={delay_seconds}s) ---")
    for i, f in enumerate(target):
        fid = f.get("id", "")
        xsec = f.get("xsecToken", "")
        nc = f.get("noteCard", {})
        title = nc.get("displayTitle", "")[:40]

        if not fid or not xsec:
            print(f"[{i+1}/{len(target)}] SKIP (missing id/xsec): {title}")
            result.skipped += 1
            continue

        print(f"[{i+1}/{len(target)}] Posting to: {title}...")
        try:
            p.post_comment_to_feed(feed_id=fid, xsec_token=xsec, content=content)
            print(f"  OK")
            result.success += 1
            commented_ids.add(fid)
            _save_state(commented_ids)
        except Exception as e:
            err_msg = str(e)
            print(f"  FAILED: {e}")
            result.failed += 1
            result.errors.append(f"post:{fid}:{err_msg[:100]}")

            # WebSocket timeout → reconnect
            if "keepalive" in err_msg.lower() or "no close frame" in err_msg.lower():
                print("  Reconnecting after WebSocket timeout...")
                try:
                    p.reconnect()
                    print("  Reconnected.")
                except Exception as recon_err:
                    print(f"  Reconnect failed: {recon_err}")
                    result.errors.append(f"reconnect:{recon_err}")
                    break

            # Check login
            try:
                if not p.check_home_login():
                    print("[pipeline] Login lost! Stopping.")
                    result.errors.append("LOGIN_LOST")
                    break
            except Exception:
                pass

        # Delay between comments
        if i < len(target) - 1:
            print(f"  Waiting {delay_seconds}s...")
            time.sleep(delay_seconds)

    p.disconnect()

    # --- Summary ---
    print(f"\n=== Done ===")
    print(f"  Searched: {result.total_searched} feeds")
    print(f"  Relevant: {result.total_relevant} feeds")
    print(f"  Targeted: {result.total_targeted} feeds")
    print(f"  Success:  {result.success}")
    print(f"  Failed:   {result.failed}")
    print(f"  Skipped:  {result.skipped}")
    if result.errors:
        print(f"  Errors:   {len(result.errors)}")
        for e in result.errors[:5]:
            print(f"    - {e}")

    return result


def verify_comments(
    keywords: list[str],
    check_text: str,
    max_check: int = 10,
    port: int = 9222,
) -> dict[str, bool]:
    """Verify that comments were posted by navigating to each feed."""
    from cdp_publish import XiaohongshuPublisher

    p = XiaohongshuPublisher(host="127.0.0.1", port=port)
    p.connect()

    if not p.check_home_login():
        print("[verify] Not logged in.")
        p.disconnect()
        return {}

    all_feeds: list[dict] = []
    seen: set[str] = set()
    for kw in keywords:
        try:
            result = p.search_feeds(keyword=kw)
            for f in result.get("feeds", []):
                fid = f.get("id", "")
                if fid and fid not in seen:
                    seen.add(fid)
                    all_feeds.append(f)
        except Exception as e:
            print(f"[verify] Search error for '{kw}': {e}")

    results: dict[str, bool] = {}
    for f in all_feeds[:max_check]:
        fid = f.get("id", "")
        xsec = f.get("xsecToken", "")
        title = (f.get("noteCard", {}).get("displayTitle", "") or "")[:40]
        if not fid or not xsec:
            continue

        url = f"https://www.xiaohongshu.com/explore/{fid}?xsec_token={xsec}&xsec_source=pc_feed"
        print(f"[verify] Checking: {title} ({fid[:16]}...)")
        p._navigate(url)
        p._sleep(3, minimum_seconds=2)

        check_result = p._evaluate(f"""
            (() => {{
                const text = document.body?.innerText || '';
                const found = text.includes({json.dumps(check_text, ensure_ascii=False)});
                return JSON.stringify({{ found, bodyLen: text.length }});
            }})()
        """)
        try:
            data = json.loads(check_result)
            results[fid] = data.get("found", False)
            status = "FOUND" if data.get("found") else "NOT FOUND"
            print(f"  {status} (bodyLen={data.get('bodyLen', '?')})")
        except json.JSONDecodeError:
            results[fid] = False
            print(f"  parse error: {check_result[:100]}")

    found = sum(1 for v in results.values() if v)
    print(f"\n[verify] Found comments on {found}/{len(results)} checked posts")
    p.disconnect()
    return results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="XHS 评论一体化流水线")
    parser.add_argument(
        "--keywords", "-k", default="",
        help="搜索关键词，| 分隔",
    )
    parser.add_argument("--content", "-c", default="", help="评论内容")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX_COMMENTS, help="最多评论数")
    parser.add_argument("--delay", type=int, default=DEFAULT_DELAY_SECONDS, help="评论间隔秒数")
    parser.add_argument("--dry-run", action="store_true", help="仅预览不发布")
    parser.add_argument("--no-exclude", action="store_true", help="不过滤机构/广告帖")
    parser.add_argument("--verify", action="store_true", help="发布后验证")
    parser.add_argument("--port", type=int, default=9222)
    parser.add_argument("--account", default=None)

    # Single comment mode
    parser.add_argument("--feed-id", default="", help="单条评论：帖子ID")
    parser.add_argument("--xsec", default="", help="单条评论：xsec_token")

    # Interactive mode
    parser.add_argument("--interactive", action="store_true", help="交互式模式")

    args = parser.parse_args()

    # --- Interactive mode ---
    if args.interactive:
        print("=== 小红书评论发布（交互式）===")
        keywords_str = input("关键词（|分隔）: ").strip()
        args.keywords = keywords_str
        content = input("评论内容: ").strip()
        args.content = content
        max_str = input(f"最多评论数 [{DEFAULT_MAX_COMMENTS}]: ").strip()
        args.max = int(max_str) if max_str else DEFAULT_MAX_COMMENTS
        delay_str = input(f"间隔秒数 [{DEFAULT_DELAY_SECONDS}]: ").strip()
        args.delay = int(delay_str) if delay_str else DEFAULT_DELAY_SECONDS
        dry = input("预览模式？(y/N): ").strip().lower()
        args.dry_run = dry in ("y", "yes")

    # --- Verify mode ---
    if args.verify:
        if not args.keywords or not args.content:
            print("验证模式需要 -k 和 -c 参数")
            sys.exit(1)
        verify_comments(
            keywords=[k.strip() for k in args.keywords.split("|") if k.strip()],
            check_text=args.content[:30],
            max_check=args.max,
            port=args.port,
        )
        return

    # --- Single comment mode ---
    if args.feed_id and args.xsec:
        if not args.content:
            print("单条评论需要 -c 参数")
            sys.exit(1)
        from cdp_publish import XiaohongshuPublisher

        p = XiaohongshuPublisher(host="127.0.0.1", port=args.port, account_name=args.account)
        p.connect()
        if not p.check_home_login():
            print("[pipeline] 未登录，请先执行 xhs login --cdp")
            p.disconnect()
            sys.exit(1)
        result = p.post_comment_to_feed(
            feed_id=args.feed_id, xsec_token=args.xsec, content=args.content,
        )
        print(f"Posted: {result}")
        p.disconnect()
        return

    # --- Batch mode ---
    if not args.keywords or not args.content:
        print("批量模式需要 -k 和 -c 参数")
        parser.print_help()
        sys.exit(1)

    keywords = [k.strip() for k in args.keywords.split("|") if k.strip()]
    if not keywords:
        print("至少需要一个关键词")
        sys.exit(1)

    search_and_comment(
        keywords=keywords,
        content=args.content,
        max_comments=args.max,
        delay_seconds=args.delay,
        dry_run=args.dry_run,
        no_exclude=args.no_exclude,
        port=args.port,
        account=args.account,
    )


if __name__ == "__main__":
    main()
