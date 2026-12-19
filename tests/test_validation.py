import unittest
import uuid
from datetime import datetime
from pydantic import ValidationError
from agent_trajectory_telemetry_proxy.models import TrajectoryState, StateDelta, InterventionRequest

class TestValidation(unittest.TestCase):
    """Exhaustive validation suite for ATTP data models."""

    def test_trajectory_state_valid_creation(self):
        """Test successful instantiation of TrajectoryState with minimal fields."""
        state = TrajectoryState(agent_id="test-agent", payload={"key": "value"})
        self.assertEqual(state.agent_id, "test-agent")
        self.assertEqual(state.payload, {"key": "value"})
        self.assertIsInstance(state.state_id, str)
        self.assertIsInstance(state.timestamp, datetime)

    def test_trajectory_state_missing_required_fields(self):
        """Test that missing agent_id raises ValidationError."""
        with self.assertRaises(ValidationError):
            TrajectoryState(payload={})

    def test_state_delta_valid_creation(self):
        """Test successful instantiation of StateDelta."""
        delta = StateDelta(
            parent_state_id="parent-uuid",
            new_state_id="new-uuid",
            diff={"a": {"from": 1, "to": 2}},
            anomaly_score=0.5
        )
        self.assertEqual(delta.anomaly_score, 0.5)
        self.assertEqual(delta.parent_state_id, "parent-uuid")

    def test_state_delta_invalid_types(self):
        """Test that invalid types for anomaly_score raise ValidationError."""
        with self.assertRaises(ValidationError):
            StateDelta(
                parent_state_id="p",
                new_state_id="n",
                diff={},
                anomaly_score="not-a-float"
            )

    def test_intervention_request_valid(self):
        """Test valid InterventionRequest."""
        req = InterventionRequest(target_state_id="uuid-123", action="HALT")
        self.assertEqual(req.action, "HALT")
        self.assertIsNone(req.payload)

    def test_intervention_request_missing_fields(self):
        """Test that missing target_state_id raises ValidationError."""
        with self.assertRaises(ValidationError):
            InterventionRequest(action="HALT")

    def test_payload_flexibility(self):
        """Test that payload accepts complex nested structures."""
        complex_payload = {"metrics": [1, 2, 3], "meta": {"active": True}}
        state = TrajectoryState(agent_id="agent-1", payload=complex_payload)
        self.assertEqual(state.payload["metrics"], [1, 2, 3])
        self.assertTrue(state.payload["meta"]["active"])

    def test_anomaly_score_bounds(self):
        """Test that anomaly_score accepts valid float values."""
        delta = StateDelta(
            parent_state_id="p",
            new_state_id="n",
            diff={},
            anomaly_score=1.0
        )
        self.assertEqual(delta.anomaly_score, 1.0)

    def test_uuid_generation(self):
        """Test that state_id is automatically generated as a valid UUID string."""
        state = TrajectoryState(agent_id="a", payload={})
        # Validate that the string is a valid UUID
        try:
            uuid.UUID(state.state_id)
        except ValueError:
            self.fail("state_id is not a valid UUID string")

    def test_metadata_default_value(self):
        """Test that metadata defaults to an empty dictionary."""
        state = TrajectoryState(agent_id="a", payload={})
        self.assertEqual(state.metadata, {})

if __name__ == "__main__":
    unittest.main()