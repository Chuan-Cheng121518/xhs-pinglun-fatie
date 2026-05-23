"""Task management and SSE streaming API routes."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from sse_manager import sse_stream, sse_global_stream
from task_manager import task_manager

router = APIRouter(tags=["tasks"])


@router.get("/tasks")
async def list_tasks(status: str = None, type: str = None, limit: int = 50, offset: int = 0):
    """List tasks with optional filters."""
    return task_manager.list_tasks(status=status, task_type=type, limit=limit, offset=offset)


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """Get task detail with logs."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    task["logs"] = task_manager.get_task_logs(task_id)
    return task


@router.get("/tasks/{task_id}/logs")
async def get_task_logs(task_id: str, after_seq: int = 0):
    """Get task logs (polling fallback)."""
    return task_manager.get_task_logs(task_id, after_seq=after_seq)


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    """Cancel a running task."""
    ok = task_manager.cancel_task(task_id)
    if not ok:
        raise HTTPException(400, "Task not running or not found")
    return {"cancelled": True}


@router.get("/events/task/{task_id}")
async def task_sse(task_id: str, request: Request):
    """SSE stream for task logs."""
    async def event_stream():
        async for payload in sse_stream(task_id):
            if await request.is_disconnected():
                break
            yield payload
    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/events/dashboard")
async def dashboard_sse(request: Request):
    """SSE stream for global dashboard events."""
    async def event_stream():
        async for payload in sse_global_stream():
            if await request.is_disconnected():
                break
            yield payload
    return StreamingResponse(event_stream(), media_type="text/event-stream")
