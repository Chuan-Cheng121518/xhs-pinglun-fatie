"""Task execution engine - thread pool, cancellation, logging."""
import uuid
import threading
import concurrent.futures
from datetime import datetime
from typing import Callable

from database import get_db
from sse_manager import sse_manager


class TaskContext:
    """Holds state for a running task."""

    def __init__(self, task_id: str, task_type: str, params: dict, account: str = None):
        self.task_id = task_id
        self.task_type = task_type
        self.account = account
        self.cancel_event = threading.Event()
        self._seq = 0
        self._lock = threading.Lock()

        # Insert task row
        import json
        db = get_db()
        db.execute(
            "INSERT INTO tasks(id, type, status, params_json, account) VALUES(?, ?, 'pending', ?, ?)",
            (task_id, task_type, json.dumps(params, ensure_ascii=False), account)
        )
        db.commit()

    def _next_seq(self):
        with self._lock:
            self._seq += 1
            return self._seq

    def log(self, level: str, message: str):
        """Thread-safe: write log to DB and broadcast via SSE."""
        seq = self._next_seq()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        db.execute(
            "INSERT INTO task_logs(task_id, level, message, seq, created_at) VALUES(?,?,?,?,?)",
            (self.task_id, level, message, seq, now)
        )
        db.commit()

        # Broadcast via SSE (fire and forget)
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(
                    sse_manager.broadcast(self.task_id, "log", {
                        "seq": seq, "level": level, "message": message,
                        "created_at": now
                    })
                )
        except Exception:
            pass  # No event loop in test context

    def progress(self, current: int, total: int, success: int, failed: int, skipped: int):
        """Broadcast progress update."""
        data = {"current": current, "total": total, "success": success,
                "failed": failed, "skipped": skipped}
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(sse_manager.broadcast(self.task_id, "progress", data))
        except Exception:
            pass

    def set_started(self):
        db = get_db()
        db.execute("UPDATE tasks SET status='running', started_at=datetime('now','localtime') WHERE id=?",
                   (self.task_id,))
        db.commit()

    def set_completed(self, result: dict):
        import json
        db = get_db()
        db.execute(
            "UPDATE tasks SET status='completed', result_json=?, completed_at=datetime('now','localtime') WHERE id=?",
            (json.dumps(result, ensure_ascii=False), self.task_id)
        )
        db.commit()
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(sse_manager.broadcast(self.task_id, "complete", result))
        except Exception:
            pass

    def set_failed(self, error: str):
        db = get_db()
        db.execute(
            "UPDATE tasks SET status='failed', error_message=?, completed_at=datetime('now','localtime') WHERE id=?",
            (error, self.task_id)
        )
        db.commit()
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(sse_manager.broadcast(
                    self.task_id, "error", {"status": "failed", "error": error}
                ))
        except Exception:
            pass

    def set_cancelled(self):
        db = get_db()
        db.execute("UPDATE tasks SET status='cancelled', completed_at=datetime('now','localtime') WHERE id=?",
                   (self.task_id,))
        db.commit()
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(sse_manager.broadcast(
                    self.task_id, "complete", {"status": "cancelled"}
                ))
        except Exception:
            pass


class TaskManager:
    """Manages task lifecycle with thread pool execution."""

    def __init__(self):
        self._tasks: dict[str, TaskContext] = {}
        self._futures: dict[str, concurrent.futures.Future] = {}
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        self._lock = threading.Lock()
        # Concurrency gates (only one comment task, one publish task at a time)
        self._comment_lock = threading.Lock()
        self._publish_lock = threading.Lock()

    def is_running(self, task_type: str = None) -> bool:
        """Check if any task (of given type) is running."""
        with self._lock:
            for ctx in list(self._tasks.values()):
                if ctx.cancel_event and not ctx.cancel_event.is_set():
                    # Task still active
                    if task_type and ctx.task_type != task_type:
                        continue
                    return True
        return False

    def start_task(self, task_type: str, params: dict, runner: Callable,
                   account: str = None) -> str:
        """Create a task and spawn it in a thread pool. Returns task_id."""
        task_id = uuid.uuid4().hex[:12]
        ctx = TaskContext(task_id, task_type, params, account=account)

        with self._lock:
            self._tasks[task_id] = ctx

        future = self._executor.submit(self._run_wrapper, ctx, runner, params)
        self._futures[task_id] = future
        return task_id

    def cancel_task(self, task_id: str) -> bool:
        """Signal cancellation. Returns True if task was running."""
        with self._lock:
            ctx = self._tasks.get(task_id)
        if ctx and not ctx.cancel_event.is_set():
            ctx.cancel_event.set()
            ctx.log("warn", "Task cancellation requested")
            return True
        return False

    def _run_wrapper(self, ctx: TaskContext, runner: Callable, params: dict):
        """Wrapper around runner: handles lifecycle and exceptions."""
        try:
            ctx.set_started()
            ctx.log("info", f"Task started: {ctx.task_type}")
            result = runner(ctx, **params)
            ctx.set_completed(result)
            ctx.log("success", f"Task completed: {ctx.task_type}")
        except Exception as e:
            import traceback
            ctx.log("error", f"Task failed: {e}")
            ctx.log("error", traceback.format_exc()[-500:])
            ctx.set_failed(str(e))
        finally:
            # Clean up future reference
            with self._lock:
                self._futures.pop(ctx.task_id, None)

    def get_task(self, task_id: str) -> dict | None:
        db = get_db()
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            return None
        return dict(row)

    def list_tasks(self, status: str = None, task_type: str = None,
                   limit: int = 50, offset: int = 0) -> list[dict]:
        db = get_db()
        conditions = []
        params = []
        if status:
            conditions.append("status = ?")
            params.append(status)
        if task_type:
            conditions.append("type = ?")
            params.append(task_type)
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        params.extend([limit, offset])
        rows = db.execute(
            f"SELECT * FROM tasks {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            params
        ).fetchall()
        return [dict(r) for r in rows]

    def get_task_logs(self, task_id: str, after_seq: int = 0) -> list[dict]:
        db = get_db()
        rows = db.execute(
            "SELECT * FROM task_logs WHERE task_id = ? AND seq > ? ORDER BY seq",
            (task_id, after_seq)
        ).fetchall()
        return [dict(r) for r in rows]


task_manager = TaskManager()
