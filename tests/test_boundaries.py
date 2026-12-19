import unittest
import os
import time
from agent_trajectory_telemetry_proxy.core import DeltaEngine, LedgerManager
from agent_trajectory_telemetry_proxy.models import TrajectoryState

class TestBoundaries(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_ledger.db"
        self.engine = DeltaEngine()

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                time.sleep(0.1)
                if os.path.exists(self.db_path):
                    os.remove(self.db_path)

    def test_empty_payload_delta(self):
        diff = self.engine.calculate_delta({}, {})
        self.assertEqual(diff, {})
        self.assertEqual(self.engine.compute_anomaly(diff), 0.0)

    def test_identical_payload_delta(self):
        prev = {"a": 1, "b": 2}
        curr = {"a": 1, "b": 2}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertEqual(diff, {})
        self.assertEqual(self.engine.compute_anomaly(diff), 0.0)

    def test_single_key_change(self):
        prev = {"a": 1}
        curr = {"a": 2}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertEqual(diff, {"a": {"from": 1, "to": 2}})
        self.assertEqual(self.engine.compute_anomaly(diff), 0.15)

    def test_anomaly_score_saturation(self):
        diff = {str(i): {"from": 0, "to": 1} for i in range(20)}
        score = self.engine.compute_anomaly(diff)
        self.assertEqual(score, 1.0)

    def test_negative_payoff_values(self):
        prev = {"val": -10.5}
        curr = {"val": -20.0}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertEqual(diff["val"]["from"], -10.5)
        self.assertEqual(diff["val"]["to"], -20.0)

    def test_key_addition_and_removal(self):
        prev = {"a": 1}
        curr = {"b": 2}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertIn("a", diff)
        self.assertIn("b", diff)
        self.assertEqual(diff["a"]["to"], None)
        self.assertEqual(diff["b"]["from"], None)

    def test_ledger_persistence_boundary(self):
        ledger = LedgerManager(self.db_path)
        state = TrajectoryState(agent_id="test_agent", payload={})
        ledger.commit_state(state)
        self.assertTrue(os.path.exists(self.db_path))

    def test_none_value_handling(self):
        prev = {"a": None}
        curr = {"a": "exists"}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertEqual(diff["a"]["from"], None)
        self.assertEqual(diff["a"]["to"], "exists")

    def test_nested_structure_identity(self):
        prev = {"meta": {"id": 1}}
        curr = {"meta": {"id": 1}}
        diff = self.engine.calculate_delta(prev, curr)
        self.assertEqual(diff, {})

    def test_large_payload_anomaly(self):
        diff = {str(i): i for i in range(5)}
        score = self.engine.compute_anomaly(diff)
        self.assertEqual(score, 0.75)

if __name__ == "__main__":
    unittest.main()