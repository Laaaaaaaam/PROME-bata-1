import aiosqlite
import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from .state_node import StateNode, Element
from .action_edge import ActionEdge
from .simhash_utils import hamming_distance, HAMMING_THRESHOLD
from .exceptions import StateNotFoundError, DatabaseError


CREATE_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA busy_timeout=5000;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS states (
    state_id TEXT PRIMARY KEY,
    elements TEXT NOT NULL,
    env TEXT NOT NULL,
    explored_ratio REAL DEFAULT 0.0,
    source_logs TEXT DEFAULT '[]',
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edges (
    edge_id TEXT PRIMARY KEY,
    from_state_id TEXT NOT NULL,
    to_state_id TEXT,
    action TEXT NOT NULL,
    aqs REAL DEFAULT 0.0,
    risk_score REAL DEFAULT 0.0,
    info_gain REAL DEFAULT 0.0,
    execution_time REAL DEFAULT 1.0,
    visits INT DEFAULT 0,
    avg_reward REAL DEFAULT 0.0,
    FOREIGN KEY (from_state_id) REFERENCES states(state_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_edges_from ON edges(from_state_id);
CREATE INDEX IF NOT EXISTS idx_states_lastseen ON states(last_seen);
"""


class SQLiteStore:
    def __init__(self, path: str):
        self.path = path
        self.logger = logging.getLogger(__name__)
        self._conn: Optional[aiosqlite.Connection] = None

    async def __aenter__(self):
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def initialize(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn._conn.text_factory = str
        await self._conn.executescript(CREATE_SQL)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def get_state(self, state_id: str) -> Optional[StateNode]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            "SELECT * FROM states WHERE state_id = ?", (state_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return self._row_to_state(row)

    async def get_or_create(
        self, state_id: str, elements: List[Element], env: List[str]
    ) -> Tuple[StateNode, bool]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")

        cursor = await self._conn.execute(
            "SELECT * FROM states WHERE state_id = ?", (state_id,)
        )
        row = await cursor.fetchone()
        if row is not None:
            return self._row_to_state(row), False

        now = datetime.utcnow().isoformat()
        elements_json = json.dumps([e.model_dump() for e in elements])
        env_json = json.dumps(env)

        try:
            await self._conn.execute(
                "INSERT INTO states (state_id, elements, env, explored_ratio, source_logs, first_seen, last_seen) VALUES (?, ?, ?, 0.0, '[]', ?, ?)",
                (state_id, elements_json, env_json, now, now),
            )
            await self._conn.commit()
            is_new = True
        except Exception:
            cursor = await self._conn.execute(
                "SELECT * FROM states WHERE state_id = ?", (state_id,)
            )
            row = await cursor.fetchone()
            if row is not None:
                return self._row_to_state(row), False
            raise

        cursor = await self._conn.execute(
            "SELECT * FROM states WHERE state_id = ?", (state_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            raise StateNotFoundError(state_id)
        return self._row_to_state(row), is_new

    async def find_similar(
        self, candidate_id: str, threshold: int = HAMMING_THRESHOLD
    ) -> Optional[StateNode]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            "SELECT state_id FROM states ORDER BY last_seen DESC LIMIT 1000"
        )
        rows = await cursor.fetchall()
        for (sid,) in rows:
            if hamming_distance(candidate_id, sid) <= threshold:
                return await self.get_state(sid)
        return None

    async def save_state(self, state: StateNode) -> None:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        elements_json = json.dumps([e.model_dump() for e in state.elements])
        env_json = json.dumps(state.env)
        source_logs_json = json.dumps(state.source_logs)
        await self._conn.execute(
            """INSERT OR REPLACE INTO states
            (state_id, elements, env, explored_ratio, source_logs, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                state.state_id,
                elements_json,
                env_json,
                state.explored_ratio,
                source_logs_json,
                state.first_seen.isoformat(),
                state.last_seen.isoformat(),
            ),
        )

    async def save_log(self, log_id: str, log_content: str, log_type: str = "L0") -> None:
        """保存日志"""
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        await self._conn.execute(
            """CREATE TABLE IF NOT EXISTS logs (
                log_id TEXT PRIMARY KEY,
                log_type TEXT,
                content TEXT,
                created_at TEXT
            )"""
        )
        await self._conn.execute(
            """INSERT OR REPLACE INTO logs (log_id, log_type, content, created_at)
            VALUES (?, ?, ?, ?)""",
            (log_id, log_type, log_content, datetime.utcnow().isoformat())
        )
        await self._conn.commit()

    async def get_logs(self, state_id: str, log_type: str = "L0") -> List[Dict[str, Any]]:
        """
        获取日志，返回结构化格式
        
        Args:
            state_id: 状态 ID（MVP 阶段暂未使用，保留接口以兼容蒸馏系统的 L0L1.distill(sid, app_name) 调用签名）
            log_type: 日志类型（默认 "L0"）
        
        Returns:
            日志列表，每个日志包含：
            - id: 日志 ID
            - log_type: 日志类型
            - content: 日志内容
            - created_at: 创建时间
            - success: 是否成功（默认 True）
        
        Note:
            MVP 阶段仅按 log_type 过滤，返回最近 100 条日志。
            后续版本可增加 state_id 过滤以支持按 session 查询。
        """
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        try:
            cursor = await self._conn.execute(
                "SELECT log_id, log_type, content, created_at FROM logs WHERE log_type = ? ORDER BY created_at DESC LIMIT 100",
                (log_type,)
            )
            rows = await cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "log_type": row[1],
                    "content": row[2],
                    "created_at": row[3],
                    "success": True,
                }
                for row in rows
            ]
        except Exception:
            self.logger.warning("获取日志失败", exc_info=True)
            return []

    async def get_all_states(self) -> List[StateNode]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute("SELECT * FROM states")
        rows = await cursor.fetchall()
        return [self._row_to_state(r) for r in rows]

    async def save_edge(self, edge: ActionEdge) -> None:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        await self._conn.execute(
            """INSERT OR REPLACE INTO edges
            (edge_id, from_state_id, to_state_id, action, aqs, risk_score, info_gain, execution_time, visits, avg_reward)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                edge.edge_id,
                edge.from_state_id,
                edge.to_state_id,
                json.dumps(edge.action),
                edge.aqs,
                edge.risk_score,
                edge.info_gain,
                edge.execution_time,
                edge.visits,
                edge.avg_reward,
            ),
        )
        await self._conn.commit()

    async def get_edge(self, edge_id: str) -> Optional[ActionEdge]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            "SELECT * FROM edges WHERE edge_id = ?", (edge_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return self._row_to_edge(row)

    async def get_edges_from(self, state_id: str) -> List[ActionEdge]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            "SELECT * FROM edges WHERE from_state_id = ?", (state_id,)
        )
        rows = await cursor.fetchall()
        return [self._row_to_edge(r) for r in rows]
        cursor = await self._conn.execute(
            "SELECT * FROM edges WHERE from_state_id = ?", (state_id,)
        )
        rows = await cursor.fetchall()
        return [self._row_to_edge(r) for r in rows]

    async def get_edges_to(self, state_id: str) -> List[ActionEdge]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            "SELECT * FROM edges WHERE to_state_id = ?", (state_id,)
        )
        rows = await cursor.fetchall()
        return [self._row_to_edge(r) for r in rows]

    async def get_unexplored_edges(self, threshold: float = 1.0) -> List[ActionEdge]:
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            """SELECT e.* FROM edges e
            LEFT JOIN states s ON e.to_state_id = s.state_id
            WHERE e.visits = 0 OR s.explored_ratio < ?""",
            (threshold,),
        )
        rows = await cursor.fetchall()
        return [self._row_to_edge(r) for r in rows]

    async def inc_visit(self, edge_id: str, reward: float) -> None:
        """Increment visit count and update average reward for an edge (atomic)."""
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        await self._conn.execute(
            """UPDATE edges 
            SET visits = visits + 1,
                avg_reward = (avg_reward * visits + ?) / (visits + 1)
            WHERE edge_id = ?""",
            (reward, edge_id),
        )
        await self._conn.commit()

    async def get_unexplored_edges_from(
        self, state_id: str, threshold: float = 1.0
    ) -> List[ActionEdge]:
        """Get unexplored edges for a specific state."""
        if self._conn is None:
            raise DatabaseError("Database not initialized")
        cursor = await self._conn.execute(
            """SELECT e.* FROM edges e
            LEFT JOIN states s ON e.to_state_id = s.state_id
            WHERE e.from_state_id = ? AND (e.visits = 0 OR s.explored_ratio < ?)""",
            (state_id, threshold),
        )
        rows = await cursor.fetchall()
        return [self._row_to_edge(r) for r in rows]

    async def update_state(self, state: StateNode) -> None:
        await self.save_state(state)

    @staticmethod
    def _row_to_state(row) -> StateNode:
        return StateNode(
            state_id=row[0],
            elements=[Element(**e) for e in json.loads(row[1])],
            env=json.loads(row[2]),
            explored_ratio=row[3],
            source_logs=json.loads(row[4]),
            first_seen=datetime.fromisoformat(row[5]),
            last_seen=datetime.fromisoformat(row[6]),
        )

    @staticmethod
    def _row_to_edge(row) -> ActionEdge:
        return ActionEdge(
            edge_id=row[0],
            from_state_id=row[1],
            to_state_id=row[2],
            action=json.loads(row[3]),
            aqs=row[4],
            risk_score=row[5],
            info_gain=row[6],
            execution_time=row[7],
            visits=row[8],
            avg_reward=row[9],
        )
