import aiosqlite

CREATE = "CREATE TABLE IF NOT EXISTS skills(skill_id TEXT,version INT,code TEXT,code_hash TEXT UNIQUE,created_at TEXT,PRIMARY KEY(skill_id,version))"


class VersionManager:
    def __init__(self, db: str):
        self.db = db

    async def init_db(self):
        async with aiosqlite.connect(self.db) as db:
            await db.execute(CREATE)
            await db.commit()

    async def save(self, skill):
        async with aiosqlite.connect(self.db) as db:
            cursor = await db.execute(
                "INSERT OR IGNORE INTO skills VALUES(?,?,?,?,?)",
                (skill.skill_id, skill.version, skill.code, skill.code_hash, skill.created_at.isoformat())
            )
            await db.commit()
            if cursor.rowcount == 0:
                raise ValueError("code_hash重复")
            return True

    async def get_by_hash(self, code_hash: str):
        async with aiosqlite.connect(self.db) as db:
            async with db.execute(
                "SELECT * FROM skills WHERE code_hash = ?", (code_hash,)
            ) as cursor:
                row = await cursor.fetchone()
                return row

    async def get_versions(self, skill_id: str):
        async with aiosqlite.connect(self.db) as db:
            async with db.execute(
                "SELECT * FROM skills WHERE skill_id = ? ORDER BY version DESC", (skill_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return rows
