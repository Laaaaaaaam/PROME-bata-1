import asyncio
import time
from typing import Protocol, Optional, cast, Any

from .protocols import Action, ActionResult


class MouseProtocol(Protocol):
    def click(self, x: int, y: int) -> bool:
        ...

    def type_text(self, text: str) -> bool:
        ...

    def scroll(self, clicks: int, x: int, y: int) -> bool:
        ...


class ActionEdgeProtocol(Protocol):
    from_state_id: str
    to_state_id: Optional[str]
    action: dict[str, Any]


class Actor:
    MAX_RETRY: int = 3
    DELAY: float = 0.5

    def __init__(self, mouse: MouseProtocol) -> None:
        self.mouse = mouse

    async def execute(self, edge: ActionEdgeProtocol) -> ActionResult:
        start = time.perf_counter()
        err: str = ""

        for attempt in range(self.MAX_RETRY + 1):
            try:
                ok = await asyncio.to_thread(self._run, edge.action)
                if ok:
                    return ActionResult(
                        success=True,
                        message="ok",
                        before_state_id=edge.from_state_id,
                        after_state_id=edge.to_state_id,
                        execution_time_ms=(time.perf_counter() - start) * 1000,
                        retry_count=attempt,
                    )
            except Exception as e:
                err = str(e)

            if attempt < self.MAX_RETRY:
                await asyncio.sleep(self.DELAY)

        return ActionResult(
            success=False,
            message=f"failed: {err}" if err else "failed",
            before_state_id=edge.from_state_id,
            after_state_id=None,
            execution_time_ms=(time.perf_counter() - start) * 1000,
            retry_count=self.MAX_RETRY,
        )

    def _run(self, action_dict: dict[str, Any]) -> bool:
        action_type = action_dict.get("type")

        if action_type == "click":
            x = action_dict.get("x")
            y = action_dict.get("y")
            if isinstance(x, int) and isinstance(y, int):
                return self.mouse.click(x, y)
            return False
        elif action_type == "type":
            text = action_dict.get("text")
            if isinstance(text, str):
                return self.mouse.type_text(text)
            return False
        elif action_type == "scroll":
            x = action_dict.get("x")
            y = action_dict.get("y")
            clicks = action_dict.get("clicks", 0)
            if isinstance(x, int) and isinstance(y, int) and isinstance(clicks, int):
                return self.mouse.scroll(clicks, x, y)
            return False
        elif action_type == "wait":
            return True

        return False
