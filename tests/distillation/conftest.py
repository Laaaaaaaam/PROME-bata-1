import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def mock_store():
    store = MagicMock()
    store.get_logs = AsyncMock(return_value=[
        {"id": "log1", "content": "Player entered room with treasure chest", "success": True},
        {"id": "log2", "content": "Player opened the chest and found gold", "success": True},
    ])
    return store


@pytest.fixture
def mock_chroma():
    chroma = MagicMock()
    chroma.exists = AsyncMock(return_value=False)
    chroma.add = AsyncMock()
    chroma.query = AsyncMock(return_value=[])
    return chroma


@pytest.fixture
def mock_graph():
    graph = MagicMock()
    graph.add_entity = AsyncMock()
    return graph


@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.chat = AsyncMock(return_value="- 发现宝箱\n- 获得金币\n- 房间探索完成")
    return llm


@pytest.fixture
def mock_bus():
    from prome.distillation.engine import EventBus
    return EventBus()


@pytest.fixture
def mock_store_l0_docs():
    """模拟包含L0文档的store，用于实验验证"""
    store = MagicMock()
    store.count = MagicMock(return_value=0)
    store.get_all = MagicMock(return_value=[])
    store.get_logs = AsyncMock(return_value=[])
    store.distilled_ids = set()
    return store
