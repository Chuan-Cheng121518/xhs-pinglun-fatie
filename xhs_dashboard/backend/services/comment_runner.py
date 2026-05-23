"""Comment pipeline logic - adapted from xhs_dual_comment.py and xhs_comment_pipeline.py."""
import time
import random
import re
import threading
from datetime import datetime, timedelta

from bridge import (
    XiaohongshuPublisher,
    ensure_chrome,
    load_dual_state, save_dual_state,
    load_single_state, save_single_state,
)
from config import ACCOUNTS
from database import get_db

# Keywords for relevance filtering
REQUIRE_KEYWORDS = ["保研", "夏令营", "预推免", "推免", "九推", "入营"]
EXCLUDE_KEYWORDS = ["官方", "机构", "vip", "课程", "报名费", "付费", "咨询"]

# Lock for state file access
_state_lock = threading.Lock()


def _parse_time_score(corner_tag: str) -> int:
    """Score a corner tag by recency. Higher = newer."""
    if not corner_tag:
        return 0
    t = corner_tag.strip()
    if "刚刚" in t:
        return 100000
    m = re.match(r"(\d+)\s*分钟前", t)
    if m:
        return 10000 - int(m.group(1))
    m = re.match(r"(\d+)\s*小时前", t)
    if m:
        return 5000 - int(m.group(1)) * 60
    m = re.match(r"(\d+)\s*天前", t)
    if m:
        return 2000 - int(m.group(1))
    m = re.match(r"(\d+)\s*月前", t)
    if m:
        return 500 - int(m.group(1)) * 30
    # MM-DD format
    m = re.match(r"(\d{1,2})-(\d{1,2})", t)
    if m:
        now = datetime.now()
        date = datetime(now.year, int(m.group(1)), int(m.group(2)))
        if date > now:
            date = datetime(now.year - 1, int(m.group(1)), int(m.group(2)))
        days_ago = (now - date).days
        return max(0, 2000 - days_ago)
    return 0


def _is_relevant(title: str, require: list[str] | None = None,
                 exclude: list[str] | None = None) -> bool:
    """Check if a feed title passes keyword filters."""
    if not title:
        return False
    t = title.lower()
    req = require or REQUIRE_KEYWORDS
    exc = exclude or EXCLUDE_KEYWORDS
    if req and not any(kw.lower() in t for kw in req):
        return False
    if exc and any(kw.lower() in t for kw in exc):
        return False
    return True


def _load_templates():
    """Load active comment templates from DB, fall back to defaults."""
    from config import DEFAULT_TEMPLATES
    db = get_db()
    rows = db.execute(
        "SELECT text FROM comment_templates WHERE is_active=1 ORDER BY sort_order"
    ).fetchall()
    if rows:
        return [r["text"] for r in rows]
    return DEFAULT_TEMPLATES[:]


def _pick_template(templates: list[str], used: set[str]) -> str:
    """Pick a random template, avoiding recently used ones."""
    available = [t for t in templates if t not in used]
    if not available:
        used.clear()
        available = list(templates)
    choice = random.choice(available)
    used.add(choice)
    return choice


def _save_comment_history(feed_id: str, title: str, author: str, text: str,
                          account: str, status: str, error: str = None,
                          task_id: str = None):
    """Record a comment attempt in DB."""
    db = get_db()
    db.execute(
        "INSERT INTO comment_history(feed_id, feed_title, feed_author, comment_text, "
        "account, status, error_message, task_id) VALUES(?,?,?,?,?,?,?,?)",
        (feed_id, title[:100] if title else "", author or "", text, account, status, error, task_id)
    )
    db.commit()


def search_feeds(keywords: list[str], port: int = 9222, account: str = "account_a",
                 max_age_days: int = 14, no_exclude: bool = False,
                 dedup_ids: set[str] | None = None) -> dict:
    """Search for feeds matching keywords. Returns preview data."""
    ensure_chrome(port=port, account=account)
    p = XiaohongshuPublisher(port=port, account_name=account)
    p.connect()

    all_feeds = []
    cutoff = datetime.now() - timedelta(days=max_age_days)

    try:
        if not p.check_home_login():
            p.disconnect()
            return {"error": "Not logged in", "feeds": []}

        for kw in keywords:
            result = p.search_feeds(kw)
            for f in result.get("feeds", []):
                fid = f.get("id") or f.get("feed_id", "")
                if dedup_ids and fid in dedup_ids:
                    continue
                title = f.get("title") or f.get("display_title") or f.get("note_title", "")
                if not no_exclude and not _is_relevant(title):
                    continue
                corner = f.get("corner_tag") or f.get("corner_tag_text", "") or ""
                time_score = _parse_time_score(corner)
                if time_score == 0 and corner:
                    # Might be MM-DD format, accept if within max_age_days
                    pass
                all_feeds.append({
                    "feed_id": fid,
                    "title": title[:100],
                    "author": f.get("author") or f.get("nickname", ""),
                    "xsec_token": f.get("xsec_token", ""),
                    "time_label": corner,
                    "time_score": time_score,
                    "is_ad": bool(f.get("is_ad") or f.get("note_type") == "video"),
                })
    finally:
        p.disconnect()

    # Sort by time score descending
    all_feeds.sort(key=lambda x: x["time_score"], reverse=True)

    return {
        "feeds": all_feeds,
        "total_found": len(all_feeds),
    }


def run_comment_batch(ctx, keywords: list[str], max_comments: int = 40,
                      delay: int = 40, max_age_days: int = 14,
                      dry_run: bool = False, accounts: list[str] | None = None,
                      no_exclude: bool = False):
    """Main comment batch runner (dual-account aware). Thread target."""
    if accounts is None:
        accounts = ["account_a"]

    templates = _load_templates()
    used_templates: set[str] = set()
    all_results = {"accounts": {}, "total_success": 0, "total_failed": 0, "total_skipped": 0}

    # Load shared dedup state
    with _state_lock:
        if len(accounts) > 1:
            dedup = load_dual_state()
        else:
            dedup = load_single_state()

    for acc_name in accounts:
        if ctx.cancel_event.is_set():
            ctx.log("warn", "Task cancelled before starting next account")
            break

        acc_cfg = ACCOUNTS.get(acc_name, {"port": 9222})
        port = acc_cfg["port"]
        results = {"success": 0, "failed": 0, "skipped": 0}

        ctx.log("info", f"Account {acc_name}: Starting on port {port}")

        # Search phase
        ctx.log("info", f"Account {acc_name}: Searching feeds...")
        search_result = search_feeds(
            keywords, port=port, account=acc_name,
            max_age_days=max_age_days, no_exclude=no_exclude,
            dedup_ids=dedup
        )

        if "error" in search_result:
            ctx.log("error", f"Account {acc_name}: {search_result['error']}")
            continue

        feeds = search_result["feeds"]
        ctx.log("info", f"Account {acc_name}: Found {len(feeds)} candidate feeds")

        # Limit
        targets = feeds[:max_comments]
        if len(targets) < max_comments:
            ctx.log("warn", f"Account {acc_name}: Only {len(targets)} feeds available (wanted {max_comments})")

        # Phase: post/comment
        p = XiaohongshuPublisher(port=port, account_name=acc_name)
        try:
            p.connect()
            if not p.check_home_login():
                ctx.log("error", f"Account {acc_name}: Not logged in")
                results["failed"] = len(targets)
                all_results["accounts"][acc_name] = results
                continue

            for i, feed in enumerate(targets):
                if ctx.cancel_event.is_set():
                    ctx.log("warn", f"Account {acc_name}: Cancelled at {i+1}/{len(targets)}")
                    results["skipped"] += len(targets) - i
                    break

                fid = feed["feed_id"]
                xsec = feed.get("xsec_token", "")
                title = feed.get("title", "")
                author = feed.get("author", "")

                comment_text = _pick_template(templates, used_templates)

                if dry_run:
                    ctx.log("info", f"[DRY RUN] [{acc_name}] {i+1}/{len(targets)}: "
                             f"'{comment_text[:40]}...' → {title[:40]}")
                    results["success"] += 1
                    dedup.add(fid)
                else:
                    try:
                        result = p.post_comment_to_feed(fid, xsec, comment_text)
                        if result and result.get("success"):
                            ctx.log("success", f"[{acc_name}] {i+1}/{len(targets)}: "
                                    f"Posted to '{title[:40]}' ({fid})")
                            results["success"] += 1
                            dedup.add(fid)
                            _save_comment_history(fid, title, author, comment_text,
                                                  acc_name, "success", task_id=ctx.task_id)
                        else:
                            err = result.get("error", "Unknown") if result else "No response"
                            ctx.log("error", f"[{acc_name}] {i+1}/{len(targets)}: "
                                    f"Failed on '{title[:40]}' — {err}")
                            results["failed"] += 1
                            _save_comment_history(fid, title, author, comment_text,
                                                  acc_name, "failed", err, ctx.task_id)
                    except Exception as e:
                        ctx.log("error", f"[{acc_name}] {i+1}/{len(targets)}: "
                                f"Exception on '{title[:40]}' — {e}")
                        results["failed"] += 1
                        _save_comment_history(fid, title, author, comment_text,
                                              acc_name, "failed", str(e), ctx.task_id)

                        # Try reconnect on WebSocket errors
                        if "WebSocket" in str(e) or "timeout" in str(e).lower():
                            ctx.log("warn", f"Account {acc_name}: Reconnecting...")
                            try:
                                p.reconnect()
                            except Exception:
                                pass

                ctx.progress(i + 1, len(targets), results["success"],
                             results["failed"], results["skipped"])

                # Delay between comments (with cancel check)
                if i < len(targets) - 1 and not dry_run:
                    for _ in range(delay):
                        if ctx.cancel_event.is_set():
                            break
                        time.sleep(1)
        finally:
            p.disconnect()

        all_results["accounts"][acc_name] = results
        all_results["total_success"] += results["success"]
        all_results["total_failed"] += results["failed"]
        all_results["total_skipped"] += results["skipped"]

        # Save state after each account
        with _state_lock:
            if len(accounts) > 1:
                save_dual_state(dedup)
            else:
                save_single_state(dedup)
        ctx.log("info", f"Account {acc_name}: Done — "
                f"s:{results['success']} f:{results['failed']} sk:{results['skipped']}")

        # Pause between accounts
        if acc_name != accounts[-1] and not ctx.cancel_event.is_set():
            pause = random.randint(60, 120)
            ctx.log("info", f"Pausing {pause}s before next account...")
            for _ in range(pause):
                if ctx.cancel_event.is_set():
                    break
                time.sleep(1)

    all_results["dedup_size"] = len(dedup)
    return all_results


def run_comment_verify(ctx, keywords: list[str], check_text: str,
                       max_check: int = 10, port: int = 9222):
    """Verify previously posted comments."""
    ctx.log("info", "Starting comment verification...")
    ensure_chrome(port=port, account="account_a")
    p = XiaohongshuPublisher(port=port, account_name="account_a")
    verified = 0
    missing = 0

    try:
        p.connect()
        if not p.check_home_login():
            ctx.log("error", "Not logged in")
            return {"verified": 0, "missing": 0, "error": "Not logged in"}

        for kw in keywords:
            if ctx.cancel_event.is_set():
                break
            if verified + missing >= max_check:
                break

            result = p.search_feeds(kw)
            for f in result.get("feeds", [])[:max_check]:
                if ctx.cancel_event.is_set():
                    break
                fid = f.get("id") or f.get("feed_id", "")
                xsec = f.get("xsec_token", "")
                title = f.get("title", "")[:40]

                # Navigate to feed and check for comment text
                try:
                    p._navigate(f"https://www.xiaohongshu.com/explore/{fid}?xsec_token={xsec}")
                    time.sleep(2)
                    js_check = p._evaluate(
                        f"document.body.innerText.indexOf({check_text!r}) > -1"
                    )
                    if js_check:
                        ctx.log("success", f"✓ Found on '{title}' ({fid})")
                        verified += 1
                    else:
                        ctx.log("warn", f"✗ Missing on '{title}' ({fid})")
                        missing += 1
                except Exception as e:
                    ctx.log("error", f"Error checking {fid}: {e}")
                    missing += 1

                ctx.progress(verified + missing, max_check, verified, missing, 0)
                time.sleep(3)
    finally:
        p.disconnect()

    return {"verified": verified, "missing": missing}
