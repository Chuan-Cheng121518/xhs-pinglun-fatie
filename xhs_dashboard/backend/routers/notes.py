"""Note publishing API routes."""
from fastapi import APIRouter, HTTPException

from models import NotePublishRequest, NoteHistoryResponse
from services.note_runner import run_note_publish
from task_manager import task_manager
from database import get_db

router = APIRouter(tags=["notes"])


@router.post("/notes/publish")
async def start_note_publish(req: NotePublishRequest):
    """Start a note publishing task. Returns task_id."""
    params = req.model_dump()
    task_id = task_manager.start_task(
        task_type="note_publish",
        params=params,
        runner=run_note_publish,
        account=req.account,
    )
    return {"task_id": task_id, "status": "started"}


@router.get("/notes/history")
async def list_note_history(limit: int = 50, offset: int = 0):
    """List past note publications."""
    db = get_db()
    rows = db.execute(
        "SELECT * FROM note_history ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (limit, offset)
    ).fetchall()
    return [dict(r) for r in rows]


@router.get("/notes/history/{note_id}")
async def get_note_detail(note_id: int):
    """Get a single note's detail."""
    db = get_db()
    row = db.execute("SELECT * FROM note_history WHERE id=?", (note_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Note not found")
    return dict(row)
