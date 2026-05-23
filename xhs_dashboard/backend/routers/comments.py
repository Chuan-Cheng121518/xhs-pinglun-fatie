"""Comment pipeline API routes."""
import json

from fastapi import APIRouter, HTTPException

from models import (
    CommentSearchRequest, CommentSearchResponse, FeedItem,
    CommentRunRequest, CommentVerifyRequest,
    CommentTemplateCreate, CommentTemplateUpdate, CommentTemplateResponse,
)
from services.comment_runner import search_feeds, run_comment_batch, run_comment_verify
from task_manager import task_manager
from bridge import load_dual_state, save_dual_state, load_single_state, save_single_state
from database import get_db

router = APIRouter(tags=["comments"])


@router.post("/comments/search", response_model=CommentSearchResponse)
async def search(req: CommentSearchRequest):
    """Search for feeds matching keywords. Returns preview list (does not post)."""
    dedup = load_dual_state() | load_single_state()
    result = search_feeds(
        keywords=req.keywords, port=req.port, account=req.account,
        max_age_days=req.max_age_days, no_exclude=req.no_exclude,
        dedup_ids=dedup,
    )
    if "error" in result:
        raise HTTPException(400, result["error"])

    feeds = [FeedItem(
        feed_id=f["feed_id"], title=f["title"], author=f["author"],
        xsec_token=f["xsec_token"], time_label=f.get("time_label", ""),
        is_ad=f.get("is_ad", False)
    ) for f in result["feeds"]]

    return CommentSearchResponse(
        feeds=feeds, total_found=result["total_found"],
        filtered=len(feeds), skipped_dedup=result["total_found"] - len(feeds)
    )


@router.post("/comments/run")
async def start_comment_run(req: CommentRunRequest):
    """Start a comment batch task. Returns task_id."""
    params = req.model_dump()
    task_id = task_manager.start_task(
        task_type="comment_batch",
        params=params,
        runner=run_comment_batch,
        account=",".join(req.accounts) if len(req.accounts) > 1 else req.accounts[0],
    )
    return {"task_id": task_id, "status": "started"}


@router.post("/comments/verify")
async def start_comment_verify(req: CommentVerifyRequest):
    """Start a comment verification task."""
    params = req.model_dump()
    task_id = task_manager.start_task(
        task_type="comment_verify",
        params=params,
        runner=run_comment_verify,
        account="account_a",
    )
    return {"task_id": task_id, "status": "started"}


# --- Comment Templates ---

@router.get("/comments/templates")
async def list_templates():
    """List all comment templates."""
    db = get_db()
    rows = db.execute(
        "SELECT * FROM comment_templates ORDER BY sort_order"
    ).fetchall()
    return [dict(r) for r in rows]


@router.post("/comments/templates", response_model=CommentTemplateResponse)
async def create_template(data: CommentTemplateCreate):
    """Create a new comment template."""
    db = get_db()
    cur = db.execute(
        "INSERT INTO comment_templates(text) VALUES(?)", (data.text,)
    )
    db.commit()
    row = db.execute("SELECT * FROM comment_templates WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.put("/comments/templates/{template_id}", response_model=CommentTemplateResponse)
async def update_template(template_id: int, data: CommentTemplateUpdate):
    """Update a comment template."""
    db = get_db()
    existing = db.execute("SELECT * FROM comment_templates WHERE id=?", (template_id,)).fetchone()
    if not existing:
        raise HTTPException(404, "Template not found")

    text = data.text if data.text is not None else existing["text"]
    is_active = 1 if data.is_active else 0 if data.is_active is False else existing["is_active"]
    db.execute(
        "UPDATE comment_templates SET text=?, is_active=?, updated_at=datetime('now','localtime') WHERE id=?",
        (text, is_active, template_id)
    )
    db.commit()
    row = db.execute("SELECT * FROM comment_templates WHERE id=?", (template_id,)).fetchone()
    return dict(row)


@router.delete("/comments/templates/{template_id}")
async def delete_template(template_id: int):
    """Delete a comment template."""
    db = get_db()
    db.execute("DELETE FROM comment_templates WHERE id=?", (template_id,))
    db.commit()
    return {"deleted": True}


# --- Dedup State ---

@router.get("/comments/dedup-state")
async def get_dedup_state():
    """Get current dedup state."""
    dual = load_dual_state()
    single = load_single_state()
    return {
        "dual": sorted(dual),
        "single": sorted(single),
        "dual_count": len(dual),
        "single_count": len(single),
    }


@router.delete("/comments/dedup-state/clear")
async def clear_dedup_state(scope: str = "dual"):
    """Clear dedup state for a scope."""
    if scope == "dual":
        save_dual_state(set())
    elif scope == "single":
        save_single_state(set())
    else:
        raise HTTPException(400, "Scope must be 'dual' or 'single'")
    return {"cleared": True, "scope": scope}


@router.delete("/comments/dedup-state/{feed_id}")
async def remove_dedup_entry(feed_id: str):
    """Remove a single feed ID from both dedup states."""
    dual = load_dual_state()
    single = load_single_state()
    dual.discard(feed_id)
    single.discard(feed_id)
    save_dual_state(dual)
    save_single_state(single)
    return {"removed": feed_id}
