"""WebSocket connection manager for real-time updates."""

from __future__ import annotations

import json
from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections per research task."""

    def __init__(self):
        self._connections: dict[int, list[WebSocket]] = {}

    async def connect(self, task_id: int, ws: WebSocket):
        await ws.accept()
        self._connections.setdefault(task_id, []).append(ws)

    def disconnect(self, task_id: int, ws: WebSocket):
        if task_id in self._connections:
            self._connections[task_id] = [
                c for c in self._connections[task_id] if c != ws
            ]

    async def send(self, task_id: int, data: dict):
        conns = list(self._connections.get(task_id, []))
        dead = []
        for ws in conns:
            try:
                await ws.send_text(json.dumps(data, ensure_ascii=False))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(task_id, ws)


ws_manager = ConnectionManager()
