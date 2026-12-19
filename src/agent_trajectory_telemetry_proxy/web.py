import asyncio
import json
import sqlite3
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# --- Models ---

class TrajectoryPoint(BaseModel):
    agent_id: str
    step: int
    reward: float
    state_hash: str
    timestamp: float = 0.0

# --- Database Layer ---

class TelemetryStore:
    def __init__(self, db_path: str = "telemetry.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trajectories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT,
                    step INTEGER,
                    reward REAL,
                    state_hash TEXT,
                    timestamp REAL
                )
            """)
            conn.commit()

    def insert(self, point: TrajectoryPoint):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO trajectories (agent_id, step, reward, state_hash, timestamp) VALUES (?, ?, ?, ?, ?)",
                (point.agent_id, point.step, point.reward, point.state_hash, time.time())
            )

    def get_latest(self, limit: int = 50) -> List[dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM trajectories ORDER BY id DESC LIMIT ?", (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]

# --- Application ---

app = FastAPI(title="Agent Trajectory Telemetry Proxy")
store = TelemetryStore()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Telemetry Proxy</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { background-color: #09090B; color: #FAFAFA; font-family: 'Inter', sans-serif; }
        .glass { background: #121214; border: 1px solid #27272A; }
        .mono { font-family: 'ui-monospace', 'SFMono-Regular', monospace; }
    </style>
</head>
<body class="p-8">
    <div class="max-w-6xl mx-auto">
        <header class="mb-8 border-b border-white/10 pb-6">
            <h1 class="text-2xl font-semibold tracking-tight">Trajectory Telemetry</h1>
            <p class="text-zinc-500 text-sm mt-1">Real-time agent state observation stream</p>
        </header>
        <div id="stream" class="grid gap-4">
            <!-- Data injected here -->
        </div>
    </div>
    <script>
        const stream = document.getElementById('stream');
        const ws = new WebSocket(`ws://${window.location.host}/ws`);
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            const el = document.createElement('div');
            el.className = 'glass p-4 rounded-lg flex justify-between items-center animate-in fade-in slide-in-from-bottom-2';
            el.innerHTML = `
                <div class="flex gap-6">
                    <span class="text-zinc-500 mono text-xs">ID: ${data.agent_id}</span>
                    <span class="text-zinc-300 mono text-sm">Step: ${data.step}</span>
                    <span class="text-emerald-400 mono text-sm font-bold">Reward: ${data.reward.toFixed(4)}</span>
                </div>
                <span class="text-zinc-600 mono text-[10px] uppercase tracking-widest">${data.state_hash.substring(0,8)}</span>
            `;
            stream.prepend(el);
            if (stream.children.length > 20) stream.lastElementChild.remove();
        };
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    return HTML_TEMPLATE

@app.post("/ingest")
async def ingest(point: TrajectoryPoint):
    store.insert(point)
    return {"status": "accepted"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            latest = store.get_latest(1)
            if latest:
                await websocket.send_json(latest[0])
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)