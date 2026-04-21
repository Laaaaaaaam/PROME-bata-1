"""
PROME 1.0 -> 2.0 迁移脚本
将 State.state_id 从 UUID 迁移为 simhash 语义哈希

用法:
    python migrate_uuid_to_simhash.py [--db-path PATH] [--dry-run]

功能:
    1. 读取旧数据库中所有 state 记录
    2. 根据 elements + env 重新计算 simhash state_id
    3. 更新 state_nodes 表的 state_id
    4. 更新 action_edges 表的 from_state_id / to_state_id 外键
    5. 输出迁移报告
"""
import asyncio
import aiosqlite
import json
import argparse
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / "src"))

from prome.world_state.simhash import compute_state_id, hamming_distance
from prome.world_state.state_node import Element


async def migrate(db_path: str, dry_run: bool = False) -> dict:
    report = {
        "total_states": 0,
        "migrated_states": 0,
        "duplicate_states": 0,
        "updated_edges": 0,
        "errors": [],
    }

    if not Path(db_path).exists():
        report["errors"].append(f"数据库文件不存在: {db_path}")
        return report

    conn = await aiosqlite.connect(db_path)
    await conn.execute("PRAGMA journal_mode=WAL")

    cursor = await conn.execute("SELECT * FROM state_nodes")
    rows = await cursor.fetchall()

    uuid_to_simhash: dict[str, str] = {}
    simhash_seen: dict[str, str] = {}

    for row in rows:
        report["total_states"] += 1
        old_id = row[0]
        elements_json = row[1]
        env_json = row[2]

        try:
            raw_elements = json.loads(elements_json)
            if isinstance(raw_elements, str):
                raw_elements = json.loads(raw_elements)
            elements = [Element(**e) for e in raw_elements]
            env = json.loads(env_json)
            if isinstance(env, str):
                env = json.loads(env)

            new_id = compute_state_id(elements, env)

            if new_id in simhash_seen:
                report["duplicate_states"] += 1
                uuid_to_simhash[old_id] = new_id
                continue

            simhash_seen[new_id] = old_id
            uuid_to_simhash[old_id] = new_id

            if not dry_run:
                await conn.execute(
                    """UPDATE state_nodes SET state_id = ? WHERE state_id = ?""",
                    (new_id, old_id),
                )

            report["migrated_states"] += 1
        except Exception as e:
            report["errors"].append(f"state {old_id}: {e}")

    if not dry_run:
        cursor = await conn.execute("SELECT edge_id, from_state_id, to_state_id FROM action_edges")
        edges = await cursor.fetchall()
        for edge_id, from_id, to_id in edges:
            new_from = uuid_to_simhash.get(from_id, from_id)
            new_to = uuid_to_simhash.get(to_id, to_id)
            if new_from != from_id or new_to != to_id:
                await conn.execute(
                    """UPDATE action_edges SET from_state_id = ?, to_state_id = ? WHERE edge_id = ?""",
                    (new_from, new_to, edge_id),
                )
                report["updated_edges"] += 1

        await conn.commit()

    await conn.close()
    return report


def main():
    parser = argparse.ArgumentParser(description="PROME UUID -> simhash 迁移脚本")
    parser.add_argument("--db-path", default="world_state.db", help="SQLite 数据库路径")
    parser.add_argument("--dry-run", action="store_true", help="仅模拟，不写入数据库")
    args = parser.parse_args()

    print(f"PROME 1.0 -> 2.0 迁移")
    print(f"数据库: {args.db_path}")
    print(f"模式: {'模拟' if args.dry_run else '实际执行'}")
    print("-" * 50)

    report = asyncio.run(migrate(args.db_path, args.dry_run))

    print(f"总状态数: {report['total_states']}")
    print(f"已迁移: {report['migrated_states']}")
    print(f"重复合并: {report['duplicate_states']}")
    print(f"更新边: {report['updated_edges']}")
    if report["errors"]:
        print(f"错误 ({len(report['errors'])}):")
        for err in report["errors"]:
            print(f"  - {err}")
    else:
        print("无错误")


if __name__ == "__main__":
    main()
