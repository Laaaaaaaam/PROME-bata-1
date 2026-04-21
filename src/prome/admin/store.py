import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import aiosqlite

from .models import ApiKeyRec, LaunchTask, ModelRoute, Provider
from .vault import dec, enc, mask

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;
CREATE TABLE IF NOT EXISTS cfg (
    k TEXT PRIMARY KEY,
    v TEXT
);
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    processed_at TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
);
CREATE INDEX IF NOT EXISTS idx_outbox_status ON outbox(status);
"""

logger = logging.getLogger(__name__)

# 三脑架构所有模块
ALL_MODULES = [
    "archivist",  # 记忆管理
    "planner",    # 规划器
    "actor",      # 执行器
    "l0_l1",      # L0→L1 蒸馏
    "l1_l2",      # L1→L2 蒸馏
    "l2_l3",      # L2→L3 蒸馏
]


class AdminStore:
    def __init__(self, db: str = "data/admin.db"):
        self.db = db
        self._initialized = False
        self._lock = asyncio.Lock()

    async def init(self) -> None:
        async with self._lock:
            if self._initialized:
                return
            Path(self.db).parent.mkdir(parents=True, exist_ok=True)
            async with aiosqlite.connect(self.db) as conn:
                await conn.execute("PRAGMA journal_mode=WAL")
                await conn.execute("PRAGMA synchronous=NORMAL")
                await conn.executescript(DDL)
                await conn.commit()
            self._initialized = True

    async def save_route(self, route: ModelRoute) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                (f"rt:{route.module}", route.model_dump_json()),
            )
            await conn.commit()

    async def get_route(self, module: str) -> Optional[ModelRoute]:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k = ?", (f"rt:{module}",)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return ModelRoute.model_validate_json(row[0])
        return None

    async def list_routes(self) -> List[ModelRoute]:
        await self.init()
        # 从数据库加载现有路由
        db_routes = {}
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k LIKE 'rt:%'"
            ) as cursor:
                async for row in cursor:
                    route = ModelRoute.model_validate_json(row[0])
                    db_routes[route.module] = route
        
        # 确保所有模块都存在
        routes: List[ModelRoute] = []
        for module in ALL_MODULES:
            if module in db_routes:
                routes.append(db_routes[module])
            else:
                # 创建默认路由
                default_route = ModelRoute(
                    module=module,
                    provider=Provider.OPENAI,
                    model_name="gpt-4o-mini",
                    temperature=0.0,
                    max_tokens=1000,
                    enabled=True
                )
                routes.append(default_route)
        
        return routes

    async def delete_route(self, module: str) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute("DELETE FROM cfg WHERE k = ?", (f"rt:{module}",))
            await conn.commit()

    async def save_key(self, provider: Provider, plain: str) -> None:
        await self.init()
        rec = ApiKeyRec(
            provider=provider,
            enc=enc(plain),
            masked=mask(plain),
        )
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                (f"key:{provider.value}", rec.model_dump_json()),
            )
            await conn.commit()

    async def get_key(self, provider: Provider) -> Optional[ApiKeyRec]:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k = ?", (f"key:{provider.value}",)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return ApiKeyRec.model_validate_json(row[0])
        return None

    async def list_keys(self) -> List[ApiKeyRec]:
        await self.init()
        keys: List[ApiKeyRec] = []
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k LIKE 'key:%'"
            ) as cursor:
                async for row in cursor:
                    keys.append(ApiKeyRec.model_validate_json(row[0]))
        return keys

    async def delete_key(self, provider: Provider) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "DELETE FROM cfg WHERE k = ?", (f"key:{provider.value}",)
            )
            await conn.commit()

    async def update_key_status(
        self, provider: Provider, status: str
    ) -> None:
        await self.init()
        rec = await self.get_key(provider)
        if rec:
            rec.status = status  # type: ignore
            rec.last_test = datetime.utcnow()
            async with aiosqlite.connect(self.db) as conn:
                await conn.execute(
                    "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                    (f"key:{provider.value}", rec.model_dump_json()),
                )
                await conn.commit()

    async def test_key(self, provider: Provider) -> bool:
        rec = await self.get_key(provider)
        if not rec:
            await self.update_key_status(provider, "fail")
            return False

        plain = dec(rec.enc)
        try:
            if provider == Provider.OPENAI:
                import httpx

                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(
                        "https://api.openai.com/v1/models",
                        headers={"Authorization": f"Bearer {plain}"},
                    )
                    ok = resp.status_code == 200
            elif provider == Provider.ANTHROPIC:
                import httpx

                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(
                        "https://api.anthropic.com/v1/models",
                        headers={"x-api-key": plain},
                    )
                    ok = resp.status_code in (200, 404)
            else:
                ok = True

            await self.update_key_status(provider, "ok" if ok else "fail")
            return ok
        except Exception as e:
            logger.error(f"Key test failed for {provider}: {e}")
            await self.update_key_status(provider, "fail")
            return False

    async def get_decrypted_key(self, provider: Provider) -> Optional[str]:
        rec = await self.get_key(provider)
        if rec:
            return dec(rec.enc)
        return None

    async def save_task(self, task: LaunchTask) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                (f"task:{task.task_id}", task.model_dump_json()),
            )
            await conn.execute(
                "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                ("task:active", task.task_id),
            )
            await conn.commit()

    async def get_task(self, task_id: str) -> Optional[LaunchTask]:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k = ?", (f"task:{task_id}",)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return LaunchTask.model_validate_json(row[0])
        return None

    async def get_active_task(self) -> Optional[LaunchTask]:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k = ?", ("task:active",)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    task_id = row[0]
                    return await self.get_task(task_id)
        return None

    async def clear_active_task(self) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute("DELETE FROM cfg WHERE k = ?", ("task:active",))
            await conn.commit()

    async def save_distill_time(self, level: str) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "REPLACE INTO cfg (k, v) VALUES (?, ?)",
                (f"distill:last:{level}", str(time.time())),
            )
            await conn.commit()

    async def get_last_distill(self, level: str) -> float:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            async with conn.execute(
                "SELECT v FROM cfg WHERE k = ?", (f"distill:last:{level}",)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return float(row[0])
        return 0.0

    async def append_outbox(self, event_type: str, payload: str) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "INSERT INTO outbox (event_type, payload) VALUES (?, ?)",
                (event_type, payload),
            )
            await conn.commit()

    async def poll_outbox(self, limit: int = 100) -> list:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            conn.row_factory = aiosqlite.Row
            async with conn.execute(
                "SELECT * FROM outbox WHERE status = 'pending' ORDER BY id ASC LIMIT ?",
                (limit,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def mark_outbox_processed(self, outbox_id: int) -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "UPDATE outbox SET status = 'processed', processed_at = datetime('now') WHERE id = ?",
                (outbox_id,),
            )
            await conn.commit()

    async def mark_outbox_failed(self, outbox_id: int, error: str = "") -> None:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            await conn.execute(
                "UPDATE outbox SET status = 'failed', processed_at = datetime('now') WHERE id = ?",
                (outbox_id,),
            )
            await conn.commit()
            logger.warning(f"Outbox event {outbox_id} marked as failed: {error}")

    async def cleanup_outbox(self, days: int = 7) -> int:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            cursor = await conn.execute(
                "DELETE FROM outbox WHERE status = 'processed' AND processed_at < datetime('now', ?)",
                (f"-{days} days",),
            )
            await conn.commit()
            deleted = cursor.rowcount
            if deleted > 0:
                logger.info(f"Cleaned up {deleted} processed outbox events older than {days} days")
            return deleted

    async def retry_failed_outbox(self, max_retries: int = 3) -> int:
        await self.init()
        async with aiosqlite.connect(self.db) as conn:
            cursor = await conn.execute(
                "UPDATE outbox SET status = 'pending', processed_at = NULL "
                "WHERE status = 'failed' AND id NOT IN ("
                "  SELECT id FROM outbox WHERE status = 'failed' "
                "  GROUP BY event_type, payload HAVING COUNT(*) > ?"
                ")",
                (max_retries,),
            )
            await conn.commit()
            retried = cursor.rowcount
            if retried > 0:
                logger.info(f"Retrying {retried} failed outbox events")
            return retried
