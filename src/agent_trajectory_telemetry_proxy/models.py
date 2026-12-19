from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

class TrajectoryState(BaseModel):
    state_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agent_id: str
    payload: Dict[str, Any]
    metadata: Dict[str, Any] = {}

class StateDelta(BaseModel):
    delta_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parent_state_id: str
    new_state_id: str
    diff: Dict[str, Any]
    anomaly_score: float = 0.0

class InterventionRequest(BaseModel):
    target_state_id: str
    action: str  # e.g., "ROLLBACK", "HALT", "OVERRIDE"
    payload: Optional[Dict[str, Any]] = None