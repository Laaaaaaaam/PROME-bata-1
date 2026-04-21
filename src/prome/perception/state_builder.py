import hashlib
from typing import List

from ..world_state import Element


def compute_state_id(elements: List[Element], env: List[str]) -> str:
    keys = sorted([f"{e.type.value}:{e.name}" for e in elements])
    content = "|".join(keys + sorted(env))
    
    h = int(hashlib.md5(content.encode()).hexdigest()[:16], 16)
    return f"{h & 0xffffffffffffffff:016x}"


def compute_frame_hash(img_bytes: bytes) -> str:
    return hashlib.md5(img_bytes).hexdigest()
