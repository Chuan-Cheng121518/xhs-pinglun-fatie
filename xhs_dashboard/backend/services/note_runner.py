"""Note publishing logic - adapted from xhs_pipeline.py."""
import os
import random
import json

from bridge import XiaohongshuPublisher, ensure_chrome, generate_cover, COVER_STYLES
from config import COVERS_DIR
from database import get_db


def run_note_publish(ctx, title: str, content: str, subtitle: str = "",
                     points: list[str] | None = None, cover_style: str = "auto",
                     image_path: str = "", auto_publish: bool = True,
                     port: int = 9222, account: str = None):
    """Publish a note to Xiaohongshu. Thread target."""
    ctx.log("info", "Starting note publish...")
    ctx.log("info", f"Title: {title}")
    ctx.log("info", f"Auto publish: {auto_publish}")

    # 1. Generate cover if no image path provided
    if not image_path or not os.path.exists(image_path):
        if cover_style == "auto":
            cover_style = random.choice(COVER_STYLES)
        ctx.log("info", f"Generating cover with style: {cover_style}")
        os.makedirs(COVERS_DIR, exist_ok=True)
        import uuid
        fname = f"note_cover_{uuid.uuid4().hex[:8]}_{cover_style}.png"
        image_path = os.path.join(COVERS_DIR, fname)
        generate_cover(
            title, subtitle=subtitle, points=points or [],
            style=cover_style, out=image_path
        )
        ctx.log("success", f"Cover generated: {image_path}")
    else:
        ctx.log("info", f"Using provided image: {image_path}")

    # 2. Ensure Chrome and login
    ctx.log("info", f"Starting Chrome on port {port}...")
    ensure_chrome(port=port, account=account)
    p = XiaohongshuPublisher(port=port, account_name=account)

    try:
        p.connect()
        if not p.check_login():
            ctx.log("warn", "Not logged into creator. Opening login page...")
            p.open_login_page()
            ctx.log("warn", "Please scan QR code to login, then the note will be published")
            # Wait for login (up to 120s)
            import time
            for _ in range(120):
                if ctx.cancel_event.is_set():
                    ctx.set_cancelled()
                    return {"status": "cancelled", "step": "login"}
                time.sleep(2)
                if p.check_login():
                    ctx.log("success", "Login detected!")
                    break
            else:
                ctx.log("error", "Login timeout")
                return {"status": "failed", "error": "Login timeout"}

        # 3. Publish the note
        ctx.log("info", "Filling publish form...")
        p.publish(title, content, [image_path])

        note_url = ""
        if auto_publish and not ctx.cancel_event.is_set():
            ctx.log("info", "Clicking publish button...")
            p._click_publish()
            ctx.log("success", "Note published!")
            import time
            time.sleep(3)
            try:
                note_url = p._evaluate("window.location.href") or ""
            except Exception:
                pass
        else:
            ctx.log("info", "Form filled but not published (auto_publish=False)")

        # 4. Record in DB
        db = get_db()
        db.execute(
            "INSERT INTO note_history(title, content, cover_path, cover_style, note_url, status, task_id) "
            "VALUES(?,?,?,?,?,?,?)",
            (title, content, image_path, cover_style, note_url,
             "success" if auto_publish else "preview_only", ctx.task_id)
        )
        db.commit()

        return {
            "status": "success" if auto_publish else "preview_only",
            "cover_path": image_path,
            "cover_style": cover_style,
            "note_url": note_url,
        }
    finally:
        p.disconnect()
