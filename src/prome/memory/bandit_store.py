"""
JSON 文件持久化 Bandit 统计存储

Phase 1 不使用 SQLite，采用 JSON 文件序列化：
- 零新增依赖
- 跨任务复用
- 开发成本低（~0.5 人天）
- Phase 2 升级为 SQLite 时接口不变
"""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Optional

from ..foundation.bandit_models import BanditStat

logger = logging.getLogger(__name__)


class FileBackedBanditStore:
    """
    JSON 文件持久化的 Bandit 统计存储。

    线程安全（读写锁），写入时全量序列化。
    Phase 1 不设容量上限（BanditStat 总量在 Phase 1 不会超过几百条）。
    """

    def __init__(self, data_dir: str = ".prome_data"):
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._file_path = self._data_dir / "bandit_stats.json"
        self._cache: dict[str, BanditStat] = {}
        self._lock = threading.Lock()
        self._load()

    @property
    def file_path(self) -> Path:
        return self._file_path

    def store(self, stat: BanditStat) -> str:
        """存储或更新 Bandit 统计"""
        key = f"{stat.skill_id}@{stat.skill_version}"
        with self._lock:
            self._cache[key] = stat
            self._flush()
        return key

    def retrieve(self, key: str) -> Optional[BanditStat]:
        """检索 Bandit 统计，返回副本"""
        with self._lock:
            stat = self._cache.get(key)
            return stat.clone() if stat else None

    def retrieve_all(self) -> dict[str, BanditStat]:
        """返回所有统计的副本"""
        with self._lock:
            return {k: v.clone() for k, v in self._cache.items()}

    def clear(self) -> None:
        """清空所有统计（同时删除文件）"""
        with self._lock:
            self._cache.clear()
            if self._file_path.exists():
                self._file_path.unlink()

    def _load(self) -> None:
        """从文件加载统计到内存缓存"""
        if not self._file_path.exists():
            return
        try:
            with open(self._file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                self._cache[k] = BanditStat(**v)
            logger.info(
                "Loaded %d bandit stats from %s",
                len(self._cache),
                self._file_path,
            )
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.warning(
                "Failed to load bandit stats from %s: %s. Starting fresh.",
                self._file_path,
                e,
            )
            self._cache.clear()

    def _flush(self) -> None:
        """将内存缓存全量写入文件"""
        try:
            data = {k: v.model_dump(mode="json") for k, v in self._cache.items()}
            tmp_path = self._file_path.with_suffix(".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            tmp_path.replace(self._file_path)
        except OSError as e:
            logger.error("Failed to persist bandit stats: %s", e)
