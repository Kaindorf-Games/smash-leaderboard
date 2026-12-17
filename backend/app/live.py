"""Live updates over WebSocket.

Every successful admin change (POST/PUT/PATCH/DELETE under /api/tournaments)
is announced to all connected browsers as

    {"type": "changed", "tournament_id": 3}     # or null for list-level changes

The clients then reload what they show. Messages carry no data themselves, so
nothing admin-only can leak through the socket.

Connections live in this process: run the backend with a single worker
(the default), or put a pub/sub (e.g. Postgres LISTEN/NOTIFY) behind it.
"""

import asyncio
import json
import re

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.types import ASGIApp, Message, Receive, Scope, Send

router = APIRouter(prefix="/api")

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
TOURNAMENT_PATH = re.compile(r"^/api/tournaments(?:/(\d+))?")


class Hub:
    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def broadcast(self, payload: dict) -> None:
        text = json.dumps(payload)
        dead = []
        for ws in list(self.clients):
            try:
                await asyncio.wait_for(ws.send_text(text), timeout=5)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


hub = Hub()


@router.websocket("/ws")
async def websocket(ws: WebSocket) -> None:
    await hub.connect(ws)
    try:
        await ws.send_text(json.dumps({"type": "hello"}))
        while True:
            # Clients may send "ping" to keep proxies from closing idle sockets.
            if await ws.receive_text() == "ping":
                await ws.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(ws)


class BroadcastChangesMiddleware:
    """Announce successful changes to tournaments after the response is sent."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in MUTATING:
            await self.app(scope, receive, send)
            return
        match = TOURNAMENT_PATH.match(scope["path"])
        if not match:
            await self.app(scope, receive, send)
            return

        status = 500

        async def capture(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        await self.app(scope, receive, capture)
        if status < 400:
            tid = int(match.group(1)) if match.group(1) else None
            await hub.broadcast({"type": "changed", "tournament_id": tid})
