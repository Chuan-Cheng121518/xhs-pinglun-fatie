"""
小红书笔记一体化发布流水线
用法：
  python xhs_pipeline.py --title "标题" --content "正文" [--image PATH] [--dry-run] [--no-publish]
  python xhs_pipeline.py --topic "关键词" --dry-run  # 先预览

或作为库导入：
  from xhs_pipeline import publish_xhs_note
  publish_xhs_note(title="标题", content="正文", image_path="cover.png")
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

# Ensure UTF-8 output on Windows consoles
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


STYLE_ROTATION = ["clean", "warm", "dark", "fresh", "xhs_red"]
STYLE_STATE_FILE = os.path.join(SCRIPT_DIR, ".xhs_cover_style_state.json")


def _load_style_index() -> int:
    try:
        with open(STYLE_STATE_FILE, "r") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return 0


def _save_style_index(idx: int) -> None:
    with open(STYLE_STATE_FILE, "w") as fh:
        json.dump(idx, fh)


def next_style() -> str:
    idx = _load_style_index()
    style = STYLE_ROTATION[idx % len(STYLE_ROTATION)]
    _save_style_index(idx + 1)
    return style


def generate_cover(title: str, subtitle: str = "", points: list[str] | None = None,
                   style: str = "auto") -> str:
    """Generate a 1:1 cover image. Returns the path to the PNG file."""
    from xhs_cover_gen import generate as cover_generate

    if style == "auto":
        style = next_style()

    out = os.path.join(tempfile.gettempdir(), f"xhs_cover_{hash(title) & 0x7FFFFFFF}.png")
    return cover_generate(title, subtitle=subtitle, points=points, style=style, out=out)


def ensure_logged_in(port: int = 9222, headless: bool = False, account: str | None = None) -> bool:
    """Ensure Chrome is running and logged into Xiaohongshu creator."""
    from chrome_launcher import ensure_chrome
    from cdp_publish import XiaohongshuPublisher

    ok = ensure_chrome(port=port, headless=headless, account=account)
    if not ok:
        print("[pipeline] Failed to start browser.", file=sys.stderr)
        return False

    publisher = XiaohongshuPublisher(host="127.0.0.1", port=port, account_name=account)
    publisher.connect()

    if publisher.check_login():
        publisher.disconnect()
        return True

    # Not logged in — open login page and wait for scan
    print("[pipeline] 未登录，正在打开登录页面...")
    print("[pipeline] 请在浏览器中扫码登录，完成后按 Enter 继续...")
    publisher.open_login_page()
    publisher.disconnect()
    input()
    return False


def publish_note(
    title: str,
    content: str,
    image_path: str = "",
    cover_subtitle: str = "",
    cover_points: list[str] | None = None,
    cover_style: str = "auto",
    auto_publish: bool = True,
    port: int = 9222,
    account: str | None = None,
):
    """Publish a note to Xiaohongshu. Generates cover image if image_path not provided."""
    from chrome_launcher import ensure_chrome
    from cdp_publish import XiaohongshuPublisher

    # Step 1: Cover image
    if image_path and os.path.isfile(image_path):
        cover = image_path
    else:
        print(f"[pipeline] Generating cover (style={cover_style})...")
        cover = generate_cover(title, subtitle=cover_subtitle, points=cover_points, style=cover_style)
        print(f"[pipeline] Cover saved: {cover}")

    # Step 2: Browser + login
    print("[pipeline] Starting browser...")
    ok = ensure_chrome(port=port, headless=False, account=account)
    if not ok:
        raise RuntimeError("Failed to start browser")

    publisher = XiaohongshuPublisher(host="127.0.0.1", port=port, account_name=account)
    publisher.connect()

    if not publisher.check_login():
        print("[pipeline] 未登录，请在浏览器中扫码登录后按 Enter 继续...")
        publisher.open_login_page()
        if sys.stdin.isatty():
            input()
            # Reconnect and re-check after user scanned QR
            publisher.disconnect()
            publisher.connect()
            if not publisher.check_login():
                publisher.disconnect()
                raise RuntimeError("Login failed. Please try again with: xhs login --cdp")
        else:
            publisher.disconnect()
            print("[pipeline] 请在浏览器中扫码登录，完成后重新运行发布命令。")
            raise SystemExit(1)

    # Step 3: Fill publish form
    print(f"[pipeline] Filling form: {title}")
    publisher.publish(title=title, content=content, image_paths=[cover])

    # Step 4: Click publish
    if auto_publish:
        print("[pipeline] Clicking publish...")
        note_link = publisher._click_publish()
        if note_link:
            print(f"[pipeline] Published: {note_link}")
        else:
            print("[pipeline] Published (link not captured).")
    else:
        print("[pipeline] Form filled. Ready to publish manually in browser.")

    publisher.disconnect()
    return cover


def main():
    parser = argparse.ArgumentParser(description="XHS 一体化流水线")
    parser.add_argument("--title", "-t", required=True, help="标题 (≤20字)")
    parser.add_argument("--content", "-c", required=True, help="正文")
    parser.add_argument("--image", "-i", default="", help="封面图路径 (不提供则自动生成)")
    parser.add_argument("--subtitle", default="", help="封面副标题")
    parser.add_argument("--points", default="", help="封面要点 (| 分隔)")
    parser.add_argument("--style", default="auto",
                        help="封面风格: clean/warm/dark/fresh/xhs_red, 默认auto自动轮换")
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不发布")
    parser.add_argument("--no-publish", action="store_true", help="填表但不点击发布按钮")
    parser.add_argument("--port", type=int, default=9222)
    parser.add_argument("--account", default=None)

    args = parser.parse_args()

    points = [p.strip() for p in args.points.split("|") if p.strip()] if args.points else None

    if args.dry_run:
        cover = generate_cover(args.title, args.subtitle, points, style=args.style)
        print(f"[DRY RUN] Title: {args.title}")
        print(f"[DRY RUN] Content: {args.content[:100]}...")
        print(f"[DRY RUN] Cover: {cover}")
        print(f"[DRY RUN] Style: {args.style}")
        print("[DRY RUN] 未实际发布。")
        return

    publish_note(
        title=args.title,
        content=args.content,
        image_path=args.image,
        cover_subtitle=args.subtitle,
        cover_points=points,
        cover_style=args.style,
        auto_publish=not args.no_publish,
        port=args.port,
        account=args.account,
    )


if __name__ == "__main__":
    main()
