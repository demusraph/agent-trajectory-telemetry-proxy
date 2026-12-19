import sqlite3
import json
import asyncio
from typing import Dict, Any, List
from datetime import datetime
from .models import TrajectoryState, StateDelta

class LedgerManager:
    """Handles SQLite persistence with WAL mode for high-concurrency telemetry."""
    def __init__(self, db_path: str = "attp_ledger.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trajectories (
                    state_id TEXT PRIMARY KEY,
                    agent_id TEXT,
                    payload TEXT,
                    timestamp DATETIME
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS deltas (
                    delta_id TEXT PRIMARY KEY,
                    parent_id TEXT,
                    new_id TEXT,
                    anomaly_score REAL
                )
            """)
            conn.commit()
        finally:
            conn.close()

    def commit_state(self, state: TrajectoryState):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO trajectories VALUES (?, ?, ?, ?)",
                (state.state_id, state.agent_id, json.dumps(state.payload), state.timestamp.isoformat())
            )
            conn.commit()
        finally:
            conn.close()

class DeltaEngine:
    """Calculates state transitions and anomaly scores."""
    @staticmethod
    def calculate_delta(prev: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
        diff = {}
        keys = set(prev.keys()) | set(current.keys())
        for k in keys:
            if prev.get(k) != current.get(k):
                diff[k] = {"from": prev.get(k), "to": current.get(k)}
        return diff

    @staticmethod
    def compute_anomaly(diff: Dict[str, Any]) -> float:
        return min(1.0, len(diff) * 0.15)

class TelemetryProxy:
    """Main orchestrator for the interception pipeline."""
    def __init__(self):
        self.ledger = LedgerManager()
        self.engine = DeltaEngine()
        self.last_states: Dict[str, TrajectoryState] = {}

    async def process_event(self, agent_id: str, new_payload: Dict[str, Any]) -> StateDelta:
        new_state = TrajectoryState(agent_id=agent_id, payload=new_payload)
        prev_state = self.last_states.get(agent_id)
        diff = {}
        anomaly = 0.0
        
        if prev_state:
            diff = self.engine.calculate_delta(prev_state.payload, new_payload)
            anomaly = self.engine.compute_anomaly(diff)
            
        delta = StateDelta(
            parent_state_id=prev_state.state_id if prev_state else "ROOT",
            new_state_id=new_state.state_id,
            diff=diff,
            anomaly_score=anomaly
        )
        
        self.ledger.commit_state(new_state)
        self.last_states[agent_id] = new_state
        return delta