"""Server-Sent Events connection manager."""
import asyncio
import json
from typing import AsyncGenerator


class SSEManager:
    """Manages SSE client connections for task log streaming."""

    def __init__(self):
        self._queues: dict[str, list[asyncio.Queue]] = {}
        self._global_queues: list[asyncio.Queue] = []

    def subscribe(self, task_id: str) -> asyncio.Queue:
        """Register a new SSE client for a task. Returns its queue."""
        q: asyncio.Queue = asyncio.Queue()
        self._queues.setdefault(task_id, []).append(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue):
        """Remove a client queue."""
        if task_id in self._queues:
            self._queues[task_id] = [x for x in self._queues[task_id] if x is not q]
            if not self._queues[task_id]:
                del self._queues[task_id]

    def subscribe_global(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._global_queues.append(q)
        return q

    def unsubscribe_global(self, q: asyncio.Queue):
        self._global_queues = [x for x in self._global_queues if x is not q]

    async def broadcast(self, task_id: str, event: str, data: dict):
        """Send an event to all clients subscribed to a task."""
        payload = json.dumps({"event": event, "data": data}, ensure_ascii=False)
        for q in self._queues.get(task_id, []):
            try:
                await q.put(payload)
            except Exception:
                pass

        # Also broadcast globally for dashboard
        for q in self._global_queues:
            try:
                await q.put(json.dumps({"event": "task_update", "data": {
                    "task_id": task_id, "event": event, **data
                }}, ensure_ascii=False))
            except Exception:
                pass


sse_manager = SSEManager()


async def sse_stream(task_id: str) -> AsyncGenerator[str, None]:
    """Async generator yielding SSE-formatted strings for a task."""
    q = sse_manager.subscribe(task_id)
    try:
        # Send initial connection event
        yield "event: connected\ndata: {}\n\n"
        while True:
            try:
                payload = await asyncio.wait_for(q.get(), timeout=30)
                msg = json.loads(payload)
                yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'], ensure_ascii=False)}\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        sse_manager.unsubscribe(task_id, q)


async def sse_global_stream() -> AsyncGenerator[str, None]:
    """Async generator for global dashboard events."""
    q = sse_manager.subscribe_global()
    try:
        yield "event: connected\ndata: {}\n\n"
        while True:
            try:
                payload = await asyncio.wait_for(q.get(), timeout=30)
                yield f"data: {payload}\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        sse_manager.unsubscribe_global(q)
