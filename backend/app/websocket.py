"""WebSocket connection manager — handles multiple clients + broadcasting."""
from __future__ import annotations
import asyncio
import json
from fastapi import WebSocket
from typing import Any


class ConnectionManager:
    """Manages all active WebSocket connections and broadcasts state snapshots."""

    def __init__(self) -> None:
        self._clients: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._clients.append(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self._clients:
                self._clients.remove(websocket)

    async def broadcast(self, data: dict) -> None:
        """Broadcast JSON to all connected clients. Remove dead connections."""
        if not self._clients:
            return
        message = json.dumps(data)
        dead = []
        async with self._lock:
            clients = list(self._clients)
        for ws in clients:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)

    async def send_to(self, websocket: WebSocket, data: dict) -> None:
        """Send to a specific client."""
        try:
            await websocket.send_text(json.dumps(data))
        except Exception:
            await self.disconnect(websocket)

    @property
    def client_count(self) -> int:
        return len(self._clients)
