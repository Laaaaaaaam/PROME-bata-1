import asyncio
import base64
import os
import tempfile
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio

from prome.admin.store import AdminStore


@pytest.fixture
def master_key() -> Generator[str, None, None]:
    key = base64.b64encode(os.urandom(32)).decode()
    old_val = os.environ.get("PROME_MASTER_KEY")
    os.environ["PROME_MASTER_KEY"] = key
    yield key
    if old_val is None:
        os.environ.pop("PROME_MASTER_KEY", None)
    else:
        os.environ["PROME_MASTER_KEY"] = old_val


@pytest.fixture
def admin_pass() -> Generator[str, None, None]:
    password = "test_admin_pass_123"
    old_val = os.environ.get("ADMIN_PASS")
    os.environ["ADMIN_PASS"] = password
    yield password
    if old_val is None:
        os.environ.pop("ADMIN_PASS", None)
    else:
        os.environ["ADMIN_PASS"] = old_val


@pytest_asyncio.fixture
async def store(master_key: str) -> AsyncGenerator[AdminStore, None]:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_admin.db")
        s = AdminStore(db=db_path)
        await s.init()
        yield s


@pytest_asyncio.fixture
async def event_bus():
    from prome.core.event_bus import UnifiedEventBus

    return UnifiedEventBus()


@pytest.fixture
def auth_headers(admin_pass: str) -> dict[str, str]:
    import base64

    creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
    return {"Authorization": f"Basic {creds}"}
