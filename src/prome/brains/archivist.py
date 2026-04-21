import asyncio
from datetime import datetime
from typing import Protocol, Any
from uuid import uuid4

from .protocols import L0Log, ActionResult
from .exceptions import InferenceLeakError, LLMTimeoutError

KEYWORDS = {"可能", "应该", "probably", "maybe", "might", "guess"}


class StoreProtocol(Protocol):
    async def save_log(self, log_id: str, log_content: str, log_type: str = "L0") -> None:
        ...


class LLMProtocol(Protocol):
    async def chat(self, prompt: str, temperature: float) -> str:
        ...


class StateProtocol(Protocol):
    state_id: str
    elements: Any
    env: list[str]


class Archivist:
    def __init__(self, store: StoreProtocol, llm: LLMProtocol) -> None:
        self.store = store
        self.llm = llm

    async def observe(self, state: StateProtocol, action_result: ActionResult) -> str:
        prompt = f"FACTS:\n{state.elements}\nACTION:{action_result.message}"
        try:
            resp = await asyncio.wait_for(
                self.llm.chat(prompt, temperature=0.0),
                timeout=10.0
            )
        except asyncio.TimeoutError as e:
            raise LLMTimeoutError(10.0) from e

        facts = [
            line[2:]
            for line in resp.split("\n")
            if line.startswith("- ") and "FACTS" not in line
        ]

        for fact in facts:
            for keyword in KEYWORDS:
                if keyword.lower() in fact.lower():
                    raise InferenceLeakError(keyword)

        log = L0Log(
            log_id=uuid4().hex,
            state_id=state.state_id,
            env=state.env,
            sources=[],
            facts=facts,
            gaps=[],
            created_at=datetime.utcnow(),
        )
        await self.store.save_log(log.log_id, log.to_yaml(), "L0")
        return log.log_id
