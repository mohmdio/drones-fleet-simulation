from typing import Set
from websockets.server import WebSocketServerProtocol


class WebSocketHub:
    def __init__(self):
        self.clients: Set[WebSocketServerProtocol] = set()

    async def register(self, ws: WebSocketServerProtocol):
        self.clients.add(ws)

    async def unregister(self, ws: WebSocketServerProtocol):
        self.clients.discard(ws)

    async def broadcast(self, message: str):
        if not self.clients:
            return
        to_remove = []
        for ws in list(self.clients):
            try:
                await ws.send(message)
            except Exception:
                to_remove.append(ws)

        for ws in to_remove:
            await self.unregister(ws)
