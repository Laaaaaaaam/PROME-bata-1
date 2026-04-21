import json
from typing import List, Set, Optional, Any


async def extract_chain(
    doc_id: Optional[str],
    chroma: Any,
    visited: Optional[Set[str]] = None,
    depth: int = 0
) -> List[str]:
    if depth > 10 or not doc_id:
        return []
    visited = visited or set()
    if doc_id in visited:
        return []
    visited.add(doc_id)
    for col in ["l1_room", "l2_session"]:
        if await chroma.exists(col, doc_id):
            docs = await chroma.query(col, "", n_results=1, where={"doc_id": doc_id})
            if docs:
                srcs = json.loads(docs[0].get("metadata", {}).get("sources", "[]"))
                chain = [doc_id]
                for s in srcs[:5]:
                    chain += await extract_chain(s, chroma, visited, depth + 1)
                return chain
    return [doc_id]
