import os
import asyncio
import json
import random
from dotenv import load_dotenv
import websockets
from websockets.server import WebSocketServerProtocol
from simulator import Simulator
from websocket_hub import WebSocketHub

load_dotenv()

async def websocket_handler(ws: WebSocketServerProtocol, path: str, hub: WebSocketHub):
    print(f"[server] connect {ws.remote_address} path={path}")
    await hub.register(ws)
    try:
        # Just to say hi
        await ws.send(json.dumps({"hello": "drones_fleet", "interval_s": 1}))
        async for _ in ws:
            pass
    finally:
        print(f"[server] disconnect {ws.remote_address}")
        await hub.unregister(ws)


async def run_server(host: str, port: int, simulator: Simulator):
    web_socket_hub = WebSocketHub()

    async def handler(ws: WebSocketServerProtocol, path: str):
        return await websocket_handler(ws, path, web_socket_hub)

    server = await websockets.serve(handler, host, port)

    print(f"WebSocket server running on ws://{host}:{port}")

    async def simulation_loop():
        while True:
            simulator.step()
            await asyncio.sleep(0.1)

    async def broadcast_loop():
        while True:
            snap = simulator.snapshot()
            await web_socket_hub.broadcast(json.dumps(snap))
            await asyncio.sleep(1.0)

    await asyncio.gather(simulation_loop(), broadcast_loop(), return_exceptions=False)
    await server.wait_closed()


def main():
    random.seed()  # To get different simulation behavior each run
    simulator = Simulator(n=3)
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8888"))
    
    asyncio.run(run_server(host, port, simulator))


if __name__ == "__main__":
    main()
