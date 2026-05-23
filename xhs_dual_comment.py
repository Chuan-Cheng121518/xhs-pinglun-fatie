"""
Dual-account XHS comment pipeline.
Two accounts post comments with shared state to avoid overlapping posts.
"""
import os
import sys
import re
import json
import time
import random
import argparse
from datetime import datetime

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
SHARED_STATE_FILE = os.path.join(SCRIPT_DIR, ".xhs_dual_comment_state.json")

# ---------------------------------------------------------------------------
# Human-like comment templates - randomly varied each time
# ---------------------------------------------------------------------------
COMMENT_TEMPLATES = [
    "宝子我也是保研过来的，我们有个保研交流群，里面很多上岸的学长学姐可以分享经验，要进的话私我~",
    "同保研人！我们这边有个群都是保研上岸的，大家互相分享信息避坑，需要的dd我拉你",
    "姐妹别焦虑，我这边有个保研群，群里氛围很好，夏令营经验文书啥的都有人分享，需要的话戳我",
    "保研路上不孤单！我们有个信息共享群，各个院校的夏令营预推免信息都会第一时间更新，想进的私我",
    "我也是今年保研，加了个群超有用，里面很多大佬分享面经和笔试题，需要的宝子找我拉你",
    "保研的宝子看过来，我们群里有往届offer holder分享经验，文书简历都有人帮忙看，想进的dd",
    "别慌！我们保研群里的前辈们超nice，各种信息互通有无。需要的私信我拉你进去~",
    "同是天涯保研人，有个信息群每天更新夏令营预推免截止时间，避免错过ddl，要进的戳我",
    "姐妹，我们这边保研上岸群有各个专业的，可以帮你做定位和择校建议，需要的话dd~",
    "保研人抱团取暖！群里有上岸清北复交的学长学姐分享经验，面试真题啥的都有，需要的私我",
    "我们保研群已经帮好多宝子成功上岸了，信息超全，文书模板面经都有，想进的戳我拉你~",
    "同路人！保研信息差真的太大了，我们的群帮你打破信息壁垒，各院校夏令营信息实时更新，dd我",
    "保研er，我们群每天都有上岸前辈在线答疑，帮你避坑，需要的私聊我拉你",
    "别焦虑！我们有个很活跃的保研交流群，分享入营经验复试技巧，还有同校队友可以组队mock，dd我",
    "同保研路上，我进了个群帮我少走了很多弯路，夏令营面试经验超多，想进的宝子扣我",
]

EXCLUDE_KEYWORDS = ["官方", "机构", "vip", "课程", "报名费", "付费", "咨询", "广告", "引流"]


def load_shared_state() -> set[str]:
    try:
        with open(SHARED_STATE_FILE, "r", encoding="utf-8") as fh:
            return set(json.load(fh))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_shared_state(ids: set[str]) -> None:
    with open(SHARED_STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(sorted(ids), fh, ensure_ascii=False, indent=2)


def pick_comment(existing_ids: set[str]) -> str:
    """Pick a comment variant, avoiding repeats within this session."""
    available = [t for t in COMMENT_TEMPLATES if t not in existing_ids]
    if not available:
        available = COMMENT_TEMPLATES
    return random.choice(available)


def run_account(
    account: str,
    port: int,
    keywords: list[str],
    max_comments: int,
    delay: int,
    dry_run: bool = False,
    max_age_days: int = 14,
):
    from cdp_publish import XiaohongshuPublisher
    import re

    shared_state = load_shared_state()
    used_templates: set[str] = set()
    success = 0
    failed = 0
    skipped = 0

    print(f"\n{'='*60}")
    print(f"  Account: {account}  |  Port: {port}  |  Target: {max_comments} comments")
    print(f"{'='*60}")

    p = XiaohongshuPublisher(host="127.0.0.1", port=port, account_name=account)
    p.connect()

    logged_in = False
    try:
        logged_in = p.check_home_login()
    except Exception:
        pass
    if not logged_in:
        print(f"[{account}] NOT LOGGED IN. Please run login first.")
        p.disconnect()
        return 0, 0, 0, ["NOT_LOGGED_IN"]

    # --- Search ---
    all_feeds: list[dict] = []
    seen_ids: set[str] = set()
    for kw in keywords:
        try:
            result = p.search_feeds(keyword=kw)
            feeds = result.get("feeds", [])
            print(f"  [{account}] '{kw}' -> {len(feeds)} results")
            for f in feeds:
                fid = f.get("id", "")
                if fid and fid not in seen_ids:
                    seen_ids.add(fid)
                    all_feeds.append(f)
        except Exception as e:
            print(f"  [{account}] search error '{kw}': {e}")

    print(f"  [{account}] Total unique feeds: {len(all_feeds)}")

    # --- Filter ---
    filtered = []
    for f in all_feeds:
        title = (f.get("noteCard", {}).get("displayTitle", "") or "").strip()
        if not title:
            continue
        if any(kw in title.lower() for kw in EXCLUDE_KEYWORDS):
            continue
        fid = f.get("id", "")
        if fid in shared_state:
            skipped += 1
            continue
        filtered.append(f)

    print(f"  [{account}] After dedup & filter: {len(filtered)} (skipped {skipped} already-commented)")

    # Time filter: skip posts older than max_age_days
    def _days_old(feed):
        """Return approx days old from cornerTag. -1 = unrecognized."""
        tags = feed.get("noteCard", {}).get("cornerTagInfo", [])
        if not tags:
            return -1
        text = tags[0].get("text", "")
        if not text:
            return -1
        if "刚刚" in text:
            return 0
        m = re.search(r'(\d+)\s*分钟前', text)
        if m:
            return 0
        m = re.search(r'(\d+)\s*小时前', text)
        if m:
            return 0
        m = re.search(r'(\d+)\s*天前', text)
        if m:
            return int(m.group(1))
        if "昨天" in text:
            return 1
        m = re.match(r'^(\d{2})-(\d{2})$', text)
        if m:
            # Estimate: assume this year. mm=1 dd=30 → ~140 days for Jan 30
            now = datetime.now()
            month, day = int(m.group(1)), int(m.group(2))
            post_date = datetime(now.year, month, day)
            if post_date > now:
                post_date = datetime(now.year - 1, month, day)
            return (now - post_date).days
        return -1

    # Filter by max age
    fresh = [f for f in filtered if 0 <= _days_old(f) <= max_age_days]
    stale = len(filtered) - len(fresh)
    if stale:
        print(f"  [{account}] Filtered {stale} stale posts (> {max_age_days} days)")

    # Sort by recency (newer first = lower days_old)
    fresh.sort(key=_days_old)
    targets = fresh[:max_comments]

    print(f"  [{account}] Targeting {len(targets)} feeds:")

    for i, f in enumerate(targets):
        nc = f.get("noteCard", {})
        title = nc.get("displayTitle", "")[:50]
        author = nc.get("user", {}).get("nickname", "")
        tags = nc.get("cornerTagInfo", [])
        time_str = tags[0].get("text", "") if tags else ""
        fid = f.get("id", "")[:20]
        print(f"    [{i+1}] {title} | {author} | {time_str} | {fid}")

    if dry_run:
        print(f"\n  [{account}] DRY RUN - no comments posted.")
        p.disconnect()
        return 0, 0, len(targets), []

    # --- Post ---
    print(f"\n  [{account}] Posting {len(targets)} comments (delay={delay}s)...")
    errors = []
    for i, f in enumerate(targets):
        fid = f.get("id", "")
        xsec = f.get("xsecToken", "")
        nc = f.get("noteCard", {})
        title = nc.get("displayTitle", "")[:40]

        if not fid or not xsec:
            skipped += 1
            continue

        comment = pick_comment(used_templates)
        used_templates.add(comment)

        print(f"  [{account}] [{i+1}/{len(targets)}] {title}...")
        posted = False
        fatal = False

        for attempt in range(2):
            try:
                p.post_comment_to_feed(feed_id=fid, xsec_token=xsec, content=comment)
                print(f"    OK: {comment[:40]}...")
                success += 1
                shared_state.add(fid)
                save_shared_state(shared_state)
                posted = True
                break
            except Exception as e:
                err_msg = str(e)
                is_ws_timeout = "keepalive" in err_msg.lower() or "no close frame" in err_msg.lower()

                if is_ws_timeout and attempt == 0:
                    print(f"    WS timeout, reconnecting & retrying...")
                    try:
                        p.reconnect()
                        time.sleep(2)
                    except Exception as re:
                        print(f"    Reconnect failed: {re}")
                        fatal = True
                        break
                    continue

                print(f"    FAILED: {err_msg[:80]}")
                errors.append(f"{fid}:{err_msg[:100]}")

                if is_ws_timeout:
                    try:
                        p.reconnect()
                    except Exception:
                        pass
                else:
                    failed += 1

                # Check if still logged in
                try:
                    if not p.check_home_login():
                        print(f"  [{account}] Login lost!")
                        errors.append("LOGIN_LOST")
                        fatal = True
                        break
                except Exception:
                    pass

                break

        if fatal:
            break

        if i < len(targets) - 1:
            print(f"    Waiting {delay}s...")
            time.sleep(delay)

    p.disconnect()
    print(f"\n  [{account}] Done: success={success}, failed={failed}, skipped={skipped}")
    return success, failed, skipped, errors


def main():
    parser = argparse.ArgumentParser(description="Dual-account XHS comment pipeline")
    parser.add_argument("-k", "--keywords", default="保研求助|保研焦虑|保研迷茫|保研经验|保研夏令营|预推免",
                        help="Search keywords, | separated")
    parser.add_argument("--max", type=int, default=40, help="Max comments per account")
    parser.add_argument("--delay", type=int, default=40, help="Delay seconds between comments")
    parser.add_argument("--dry-run", action="store_true", help="Preview only, no posting")
    parser.add_argument("--max-age", type=int, default=14, help="Max post age in days (default: 14)")
    parser.add_argument("--account", default="", help="Run single account only (account_a or account_b)")
    parser.add_argument("--port-a", type=int, default=9222)
    parser.add_argument("--port-b", type=int, default=9223)
    args = parser.parse_args()

    keywords = [k.strip() for k in args.keywords.split("|") if k.strip()]

    accounts = [
        ("account_a", args.port_a),
        ("account_b", args.port_b),
    ]

    if args.account:
        accounts = [(a, p) for a, p in accounts if a == args.account]
        if not accounts:
            print(f"Unknown account: {args.account}")
            sys.exit(1)

    print(f"=== Dual-Account XHS Comment Pipeline ===")
    print(f"  Keywords: {keywords}")
    print(f"  Max per account: {args.max}")
    print(f"  Delay: {args.delay}s")
    print(f"  Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print(f"  Max age: {args.max_age} days")
    print(f"  Accounts: {[a for a, _ in accounts]}")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    shared_state = load_shared_state()
    print(f"  Already-commented posts: {len(shared_state)}")

    total_success = 0
    total_failed = 0
    all_errors = []

    for acc_name, acc_port in accounts:
        s, f, sk, errors = run_account(
            account=acc_name,
            port=acc_port,
            keywords=keywords,
            max_comments=args.max,
            delay=args.delay,
            dry_run=args.dry_run,
            max_age_days=args.max_age,
        )
        total_success += s
        total_failed += f
        all_errors.extend(errors)

        # Pause between accounts
        if len(accounts) > 1 and acc_name != accounts[-1][0]:
            wait = random.randint(60, 120)
            print(f"\n  Pausing {wait}s before next account...")
            time.sleep(wait)

    print(f"\n{'='*60}")
    print(f"  FINAL: {total_success} succeeded, {total_failed} failed")
    print(f"  Shared state: {len(load_shared_state())} total posts covered")
    if all_errors:
        print(f"  Errors ({len(all_errors)}):")
        for e in all_errors[:10]:
            print(f"    - {e}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
