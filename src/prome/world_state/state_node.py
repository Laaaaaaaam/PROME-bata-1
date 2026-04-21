from pydantic import BaseModel, Field, field_validator
from typing import List
from datetime import datetime
from enum import Enum


class ElementType(str, Enum):
    BUTTON = "button"
    TEXT = "text"
    ICON = "icon"
    WINDOW = "window"
    INPUT = "input"


class Affordance(str, Enum):
    CLICKABLE = "clickable"
    DRAGGABLE = "draggable"
    TYPEABLE = "typeable"


class Element(BaseModel):
    type: ElementType
    name: str
    position: tuple[int, int, int, int]
    affordances: List[Affordance] = Field(default_factory=list)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, v: str) -> str:
        if isinstance(v, str):
            return v.lower().strip()
        return v


class StateNode(BaseModel):
    state_id: str
    elements: List[Element]
    env: List[str]
    explored_ratio: float = 0.0
    source_logs: List[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("state_id")
    @classmethod
    def validate_state_id(cls, v: str) -> str:
        if len(v) != 16:
            raise ValueError(f"state_id must be 16 characters, got {len(v)}")
        valid_chars = set("0123456789abcdef")
        if not set(v) <= valid_chars:
            raise ValueError(f"state_id must contain only hex characters, got {v}")
        return v
