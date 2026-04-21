from pydantic import BaseModel, model_validator
from typing import Literal, Optional
from datetime import datetime
from uuid import uuid4


class Action(BaseModel):
    type: Literal["click", "type", "scroll", "wait"]
    x: Optional[int] = None
    y: Optional[int] = None
    text: Optional[str] = None

    @model_validator(mode="after")
    def validate_action(self) -> "Action":
        if self.type == "click":
            if self.x is None or self.y is None:
                raise ValueError("click action requires x and y coordinates")
        elif self.type == "type":
            if self.text is None:
                raise ValueError("type action requires text")
        elif self.type == "scroll":
            if self.x is None or self.y is None:
                raise ValueError("scroll action requires x and y coordinates")
        return self


class ActionResult(BaseModel):
    success: bool
    message: str
    before_state_id: str
    after_state_id: Optional[str] = None
    execution_time_ms: float
    retry_count: int = 0


class L0Log(BaseModel):
    log_id: str
    state_id: str
    env: list[str]
    sources: list[str]
    facts: list[str]
    gaps: list[str]
    confidence: float = 1.0
    created_at: datetime

    def to_yaml(self) -> str:
        facts_section = "\n".join(f"- {f}" for f in self.facts)
        gaps_section = "\n".join(f"- {g}" for g in self.gaps)
        return (
            f"---\n"
            f"id: {self.log_id}\n"
            f"level: L0\n"
            f"state_id: {self.state_id}\n"
            f"---\n"
            f"## FACTS\n{facts_section}\n"
            f"## GAPS\n{gaps_section}"
        )
