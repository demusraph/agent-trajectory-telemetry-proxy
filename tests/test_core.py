import unittest
import os
import sqlite3
import asyncio
from datetime import datetime
from agent_trajectory_telemetry_proxy.models import TrajectoryState, StateDelta
from agent_trajectory_telemetry_proxy.core import LedgerManager, DeltaEngine, TelemetryProxy

class TestCoreComponents(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_ledger.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                pass

    def test_ledger_initialization(self):
        ledger = LedgerManager(self.db_path)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        self.assertIn("trajectories", tables)
        self.assertIn("deltas", tables)

    def test_ledger_commit_state(self):
        ledger = LedgerManager(self.db_path)
        state = TrajectoryState(agent_id="test_agent", payload={"val": 1})
        ledger.commit_state(state)
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("SELECT agent_id FROM trajectories WHERE state_id=?", (state.state_id,)).fetchone()
        conn.close()
        self.assertEqual(row[0], "test_agent")

    def test_delta_engine_logic(self):
        prev = {"a": 1, "b": 2}
        curr = {"a": 1, "b": 3, "c": 4}
        diff = DeltaEngine.calculate_delta(prev, curr)
        self.assertEqual(diff["b"]["from"], 2)
        self.assertEqual(diff["b"]["to"], 3)
        self.assertEqual(diff["c"]["to"], 4)
        self.assertNotIn("a", diff)

    def test_anomaly_scoring(self):
        diff = {"k1": {}, "k2": {}, "k3": {}}
        score = DeltaEngine.compute_anomaly(diff)
        self.assertAlmostEqual(score, 0.45, places=2)
        large_diff = {str(i): {} for i in range(20)}
        self.assertEqual(DeltaEngine.compute_anomaly(large_diff), 1.0)

    def test_proxy_process_event_root(self):
        proxy = TelemetryProxy()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        delta = loop.run_until_complete(proxy.process_event("a1", {"x": 1}))
        self.assertEqual(delta.parent_state_id, "ROOT")
        self.assertEqual(len(proxy.last_states), 1)

    def test_proxy_process_event_chain(self):
        proxy = TelemetryProxy()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        d1 = loop.run_until_complete(proxy.process_event("a1", {"x": 1}))
        d2 = loop.run_until_complete(proxy.process_event("a1", {"x": 2}))
        self.assertEqual(d2.parent_state_id, d1.new_state_id)
        self.assertIn("x", d2.diff)

    def test_trajectory_state_model(self):
        state = TrajectoryState(agent_id="test", payload={})
        self.assertIsInstance(state.state_id, str)
        self.assertIsInstance(state.timestamp, datetime)

    def test_state_delta_model(self):
        delta = StateDelta(parent_state_id="p", new_state_id="n", diff={})
        self.assertEqual(delta.parent_state_id, "p")
        self.assertEqual(delta.anomaly_score, 0.0)

    def test_ledger_persistence_integrity(self):
        ledger = LedgerManager(self.db_path)
        payload = {"complex": [1, 2, 3], "nested": {"a": True}}
        state = TrajectoryState(agent_id="test", payload=payload)
        ledger.commit_state(state)
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("SELECT payload FROM trajectories").fetchone()
        conn.close()
        self.assertIsNotNone(row)

if __name__ == "__main__":
    unittest.main()