import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio

from prome.core.event_bus import UnifiedEventBus, reset_event_bus


@pytest.fixture(scope="function", autouse=True)
def reset_event_bus_fixture() -> Generator[None, None, None]:
    os.environ["PROME_ENV"] = "test"
    reset_event_bus()
    yield
    reset_event_bus()
    os.environ.pop("PROME_ENV", None)


@pytest_asyncio.fixture
async def event_bus() -> AsyncGenerator[UnifiedEventBus, None]:
    bus = UnifiedEventBus()
    yield bus
    bus.clear_all_subscribers()
    bus.clear_history()


@pytest.fixture
def mock_store():
    from unittest.mock import AsyncMock, MagicMock
    store = MagicMock()
    store.get_logs = AsyncMock(return_value=[
        {"id": "log1", "content": "Test log content"}
    ])
    store.initialize = AsyncMock()
    store.close = AsyncMock()
    return store


@pytest.fixture
def mock_chroma():
    from unittest.mock import AsyncMock, MagicMock
    chroma = MagicMock()
    chroma.exists = AsyncMock(return_value=False)
    chroma.add = AsyncMock()
    chroma.query = AsyncMock(return_value=[
        {"id": "doc1", "document": "Test document", "metadata": {"app_name": "game1"}}
    ])
    return chroma


@pytest.fixture
def mock_graph():
    from unittest.mock import AsyncMock, MagicMock
    graph = MagicMock()
    graph.add_entity = AsyncMock()
    return graph


@pytest.fixture
def mock_llm():
    from unittest.mock import AsyncMock, MagicMock
    llm = MagicMock()
    llm.chat = AsyncMock(return_value="- Fact 1\n- Fact 2\n- Fact 3")
    return llm
