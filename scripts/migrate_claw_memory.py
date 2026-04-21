import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def migrate(
    src: str,
    target: str,
    dry: bool = False,
    batch_size: int = 100,
) -> Dict[str, Any]:
    src_path = Path(src)
    if not src_path.exists():
        logger.error(f"Source path does not exist: {src}")
        return {"success": False, "error": "Source path not found"}

    json_files = list(src_path.glob("*.json"))
    if not json_files:
        logger.warning(f"No JSON files found in {src}")
        return {"success": True, "migrated": 0, "errors": 0}

    stats = {
        "success": True,
        "migrated": 0,
        "errors": 0,
        "skipped": 0,
        "files_processed": 0,
    }

    from prome.memory.chroma_vector_db import ChromaVectorDB
    from prome.world_state.sqlite_store import SQLiteStore

    chroma: Optional[ChromaVectorDB] = None
    store: Optional[SQLiteStore] = None

    if not dry:
        try:
            chroma = ChromaVectorDB(target)
            store = SQLiteStore(f"{target}/world_state.db")
            await store.initialize()
        except Exception as e:
            logger.error(f"Failed to initialize target storage: {e}")
            return {"success": False, "error": str(e)}

    for json_file in json_files:
        try:
            logger.info(f"Processing {json_file.name}...")
            data = _load_json_file(json_file)

            if data is None:
                stats["skipped"] += 1
                continue

            items = _normalize_data(data)

            for i, item in enumerate(items):
                if dry:
                    stats["migrated"] += 1
                    continue

                try:
                    await _migrate_item(item, chroma, store)
                    stats["migrated"] += 1
                except Exception as e:
                    logger.error(f"Failed to migrate item {i}: {e}")
                    stats["errors"] += 1

                if (i + 1) % batch_size == 0:
                    logger.info(f"Processed {i + 1}/{len(items)} items")

            stats["files_processed"] += 1

        except Exception as e:
            logger.error(f"Failed to process {json_file}: {e}")
            stats["errors"] += 1

    if store:
        await store.close()

    logger.info(f"Migration complete: {stats}")
    return stats


def _load_json_file(path: Path) -> Optional[Any]:
    try:
        content = path.read_text(encoding="utf-8")
        return json.loads(content)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {path}: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to read {path}: {e}")
        return None


def _normalize_data(data: Any) -> List[Dict]:
    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        if "records" in data:
            return data["records"]
        elif "data" in data:
            return data["data"] if isinstance(data["data"], list) else [data["data"]]
        else:
            return [data]
    else:
        return [{"value": data}]


async def _migrate_item(
    item: Dict,
    chroma: Optional[Any],
    store: Optional[Any],
) -> None:
    item_type = item.get("type", "unknown")

    if item_type == "error_case" or "error" in item:
        if chroma and hasattr(chroma, "store_error_case"):
            from prome.core.schemas import ExecutionLog
            from prome.core.schemas import Action as SchemaAction
            from uuid import uuid4
            from datetime import datetime

            log = ExecutionLog(
                log_id=uuid4(),
                timestamp=datetime.utcnow(),
                pre_state=item.get("pre_state", {}),
                action=SchemaAction(
                    skill_name=item.get("skill_name", "unknown"),
                    parameters=item.get("parameters", {}),
                ),
                expected_outcome=item.get("expected_outcome", ""),
                actual_feedback=item.get("actual_feedback", {}),
                success=False,
                error_delta=item.get("error", ""),
            )
            chroma.store_error_case(log)

    elif item_type == "success_case" or item.get("success"):
        if chroma and hasattr(chroma, "store_success_case"):
            from prome.core.schemas import ExecutionLog
            from prome.core.schemas import Action as SchemaAction
            from uuid import uuid4
            from datetime import datetime

            log = ExecutionLog(
                log_id=uuid4(),
                timestamp=datetime.utcnow(),
                pre_state=item.get("pre_state", {}),
                action=SchemaAction(
                    skill_name=item.get("skill_name", "unknown"),
                    parameters=item.get("parameters", {}),
                ),
                expected_outcome=item.get("expected_outcome", ""),
                actual_feedback=item.get("actual_feedback", {}),
                success=True,
            )
            chroma.store_success_case(log)

    elif item_type == "state" or "state_id" in item:
        if store and "elements" in item:
            from prome.world_state.state_node import Element

            elements = [
                Element(**e) if isinstance(e, dict) else e
                for e in item.get("elements", [])
            ]
            env = item.get("env", [])
            state_id = item.get("state_id", "")
            if state_id:
                await store.get_or_create(state_id, elements, env)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Migrate claw memory to prome format")
    parser.add_argument("src", help="Source directory containing JSON files")
    parser.add_argument("target", help="Target directory for migrated data")
    parser.add_argument("--dry", action="store_true", help="Dry run without writing")
    parser.add_argument("--batch-size", type=int, default=100, help="Batch size for processing")

    args = parser.parse_args()

    result = asyncio.run(migrate(args.src, args.target, args.dry, args.batch_size))

    if result.get("success"):
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
