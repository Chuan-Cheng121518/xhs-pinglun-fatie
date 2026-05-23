"""Dashboard stats API routes."""
from fastapi import APIRouter
from database import get_db

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/stats")
async def dashboard_stats():
    """Return dashboard summary statistics."""
    db = get_db()

    # Tasks today
    row = db.execute(
        "SELECT COUNT(*) as cnt FROM tasks WHERE date(created_at) = date('now','localtime')"
    ).fetchone()
    tasks_today = row["cnt"] if row else 0

    # Running tasks
    row = db.execute("SELECT COUNT(*) as cnt FROM tasks WHERE status='running'").fetchone()
    active_tasks = row["cnt"] if row else 0

    # Comments posted (ever)
    row = db.execute(
        "SELECT COUNT(*) as cnt FROM comment_history WHERE status='success'"
    ).fetchone()
    comments_posted = row["cnt"] if row else 0

    # Notes published
    row = db.execute(
        "SELECT COUNT(*) as cnt FROM note_history WHERE status='success'"
    ).fetchone()
    notes_published = row["cnt"] if row else 0

    return {
        "tasks_today": tasks_today,
        "active_tasks": active_tasks,
        "comments_posted": comments_posted,
        "notes_published": notes_published,
    }


@router.get("/dashboard/activity")
async def dashboard_activity(limit: int = 20):
    """Return recent activity from task logs."""
    db = get_db()
    rows = db.execute(
        "SELECT tl.*, t.type as task_type FROM task_logs tl "
        "JOIN tasks t ON tl.task_id = t.id "
        "ORDER BY tl.created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    return [dict(r) for r in rows]
