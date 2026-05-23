"""Settings CRUD API routes."""
from fastapi import APIRouter
from models import SettingsUpdate
from database import get_db

router = APIRouter(tags=["settings"])


@router.get("/settings")
async def get_settings():
    """Get all settings as a dict."""
    db = get_db()
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


@router.put("/settings")
async def update_settings(data: SettingsUpdate):
    """Batch update settings."""
    db = get_db()
    for key, value in data.settings.items():
        db.execute(
            "INSERT INTO settings(key, value, updated_at) VALUES(?, ?, datetime('now','localtime')) "
            "ON CONFLICT(key) DO UPDATE SET value=?, updated_at=datetime('now','localtime')",
            (key, str(value), str(value))
        )
    db.commit()
    return {"updated": len(data.settings)}
