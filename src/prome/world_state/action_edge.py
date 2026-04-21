from pydantic import BaseModel, Field
from typing import Dict, Optional
from uuid import uuid4


class ActionEdge(BaseModel):
    edge_id: str = Field(default_factory=lambda: str(uuid4()))
    from_state_id: str
    to_state_id: Optional[str] = None
    action: Dict
    aqs: float = 0.0
    risk_score: float = 0.0
    info_gain: float = 0.0
    execution_time: float = 1.0
    visits: int = 0
    avg_reward: float = 0.0

    @property
    def is_unexplored(self) -> bool:
        return self.visits == 0 or self.to_state_id is None
