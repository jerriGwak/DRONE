import asyncio
import json
import threading
from typing import Any, Dict, Set
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn


class VizServer:
    def __init__(self, host: str, port: int, fps: float = 10.0):
        self.host = host
        self.port = port
        self.interval = 1.0 / max(1.0, fps)
        self.latest_payload: Dict[str, Any] = {
            "state": "INIT",
            "reason": "대기 중",
            "x": 0.0,
            "y": 0.0,
            "min_front_dist": 0.0,
            "vx": 0.0,
            "vy": 0.0,
            "points": [],
        }
        self._lock = threading.Lock()
        self._clients: Set[WebSocket] = set()
        self._thread: threading.Thread | None = None
        self.app = self._build_app()

    def _build_app(self) -> FastAPI:
        app = FastAPI()
        outer = self

        @app.get("/")
        async def index():
            with open("index.html", "r", encoding="utf-8") as f:
                return HTMLResponse(f.read())

        @app.websocket("/ws")
        async def ws_endpoint(ws: WebSocket):
            await ws.accept()
            outer._clients.add(ws)
            try:
                while True:
                    payload_copy = outer.get_payload()
                    await ws.send_text(json.dumps(payload_copy))
                    await asyncio.sleep(outer.interval)
            except WebSocketDisconnect:
                outer._clients.discard(ws)
            except Exception:
                outer._clients.discard(ws)

        return app

    def update_payload(self, data: Dict[str, Any]):
        with self._lock:
            self.latest_payload = data

    def get_payload(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self.latest_payload)

    def start_in_background(self):
        def _run():
            uvicorn.run(self.app, host=self.host, port=self.port, log_level="warning")

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
