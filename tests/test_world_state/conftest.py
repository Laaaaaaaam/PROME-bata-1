import pytest
import pytest_asyncio
from prome.world_state import Element, ElementType, Affordance, SQLiteStore


@pytest.fixture
def btn() -> Element:
    return Element(
        type=ElementType.BUTTON,
        name="Start",
        position=(0, 0, 100, 50),
        affordances=[Affordance.CLICKABLE],
    )


@pytest.fixture
def txt() -> Element:
    return Element(
        type=ElementType.TEXT,
        name="Hello World",
        position=(10, 10, 200, 60),
    )


@pytest_asyncio.fixture
async def store(tmp_path) -> SQLiteStore:
    db_path = str(tmp_path / "test.db")
    s = SQLiteStore(db_path)
    await s.initialize()
    yield s
    await s.close()
