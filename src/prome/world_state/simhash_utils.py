import hashlib
import logging
from typing import List

logger = logging.getLogger(__name__)

from simhash import Simhash

from .state_node import Element

HAMMING_THRESHOLD = 3


def compute_state_id(elements: List[Element], env: List[str]) -> str:
    keys = sorted([f"{e.type.value}:{e.name}" for e in elements])
    content = "|".join(keys + sorted(env))
    try:
        h = Simhash(content).value
    except Exception:
        logger.debug("Simhash计算失败，降级到MD5")
        h = int(hashlib.md5(content.encode()).hexdigest()[:16], 16)
    return f"{h & 0xffffffffffffffff:016x}"


def hamming_distance(id_a: str, id_b: str) -> int:
    return bin(int(id_a, 16) ^ int(id_b, 16)).count("1")


def is_same_state(id_a: str, id_b: str, threshold: int = HAMMING_THRESHOLD) -> bool:
    return hamming_distance(id_a, id_b) <= threshold


def calculate_aqs(info_gain: float, exec_time: float, risk: float) -> float:
    return info_gain / (exec_time + risk * 100 + 1e-6)
