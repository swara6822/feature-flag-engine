from __future__ import annotations

import json
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """
    Tracks every open WebSocket connection and fans out messages to all of them.

    Usage:
        # In a route handler (async):
        await manager.broadcast({"event": "TOGGLE", "entity_type": "feature_flag", "data": {...}})

    Dead connections are silently removed during broadcast so they never
    accumulate in the connection list.
    """

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """
        Send a JSON payload to every connected client.
        Connections that error are removed from the pool silently.
        default=str handles UUID and datetime serialisation automatically.
        """
        text = json.dumps(payload, default=str)
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.remove(ws)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


# ---------------------------------------------------------------------------
# Module-level singleton — import this everywhere:
#   from app.websocket.manager import manager
# ---------------------------------------------------------------------------
manager = ConnectionManager()