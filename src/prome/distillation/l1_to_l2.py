import asyncio
import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

LLM_TIMEOUT = 90
MAX_RETRIES = 3

L1_L2_PROMPT_TEMPLATE = """你是一个游戏 AI 的知识提炼专家。

以下是从游戏教程中提炼出的 L1 经验教训。请将这些具体经验进一步抽象为**会话级知识**（L2）。

**L1 经验教训：**
{l1_content}

**任务要求：**
1. 从上述经验中提炼出 3-5 条**会话级知识**，这些知识应该：
   - 比 L1 更抽象、更具概括性
   - 适用于同一类游戏（不仅仅是这个游戏）
   - 包含可执行的策略或原则

2. 输出格式：每条知识以 "- " 开头，后面紧跟知识内容。

3. 每条知识应包含：
   - 核心原则（如"资源优先"、"风险前置"）
   - 简要说明（为什么重要、如何应用）

**示例输出：**
- 资源优先原则：在任何生存类游戏中，优先保障基础资源（食物、材料）的储备，再考虑发展和探索。这确保你在面对突发威胁时有足够的缓冲。
- 风险前置策略：对所有可预见的威胁提前准备对策，将被动应对转为主动规划。例如在季节变化前准备好相应装备。
- 环境协同思维：利用游戏环境中的生物关系、地形特征来创造优势，降低正面冲突的成本。

请开始提炼："""


class L1L2:
    def __init__(self, chroma: Any, llm: Any):
        self.c = chroma
        self.l = llm

    async def distill(self, session_id: str, app_name: str) -> Optional[str]:
        doc_id = f"l2_{session_id[:12]}"
        if await self.c.exists("l2_session", doc_id):
            return doc_id
        docs = await self.c.query("l1_room", app_name, n_results=20)
        if not docs:
            return None
        content = "\n".join(d.get("document", "")[:500] for d in docs[:10])
        prompt = L1_L2_PROMPT_TEMPLATE.format(l1_content=content)
        
        resp = None
        last_err = None
        for attempt in range(MAX_RETRIES):
            try:
                resp = await asyncio.wait_for(
                    self.l.chat(prompt, temperature=0.3),
                    timeout=LLM_TIMEOUT,
                )
                break
            except asyncio.TimeoutError:
                last_err = TimeoutError(f"LLM timeout ({LLM_TIMEOUT}s, attempt {attempt+1}/{MAX_RETRIES})")
                logger.warning(str(last_err))
            except Exception as e:
                last_err = e
                logger.warning(f"LLM call failed (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(2 ** attempt)
        
        if resp is None:
            logger.error(f"L1→L2 LLM call ultimately failed: {last_err}")
            return None
        
        # 容错解析：支持多种格式
        facts = self._parse_response(resp)
        
        if not facts:
            logger.warning(f"L1→L2 解析失败，原始响应: {resp[:200]}")
            # 如果解析失败，使用原始响应作为知识（降级处理）
            facts = [resp.strip()]
        
        meta = {
            "level": "L2",
            "session_id": session_id,
            "app_name": app_name,
            "sources": json.dumps([d.get("id", "") for d in docs[:5]])[:900],
            "confidence": 0.85,
            "l1_doc_count": len(docs),
            "extracted_facts_count": len(facts)
        }
        await self.c.add("l2_session", "\n".join(facts), meta, doc_id)
        logger.info(f"L2 蒸馏完成：{doc_id}，提炼 {len(facts)} 条知识")
        return doc_id
    
    def _parse_response(self, text: str) -> list:
        """容错解析 LLM 返回的知识列表"""
        if not text or not text.strip():
            return []
        
        facts = []
        for line in text.split('\n'):
            stripped = line.strip()
            # 支持多种前缀
            if stripped.startswith('- ') or stripped.startswith('* ') or stripped.startswith('• '):
                cleaned = stripped[2:].strip()
                if cleaned:
                    facts.append(cleaned)
            # 支持数字前缀：1. xxx
            elif stripped and stripped[0].isdigit() and '.' in stripped[:3]:
                cleaned = stripped.split('.', 1)[-1].strip()
                if cleaned:
                    facts.append(cleaned)
        
        return facts
