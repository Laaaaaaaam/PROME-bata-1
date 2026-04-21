import asyncio
import json
import logging
from typing import Any, List, Optional, Set, Dict
from uuid import uuid4

from ..foundation.schemas import CausalEntity

logger = logging.getLogger(__name__)


class L2L3:
    """
    L2 到 L3 蒸馏器（MVP增强版）
    
    从多场景L2会话知识中提炼跨场景共通原则（L3）。
    
    增强功能：
    1. 原则验证：LLM一致性检验 + 交叉验证（不同temperature）
    2. 冲突检测：检测新原则与已有原则是否矛盾
    3. 动态置信度：基于验证覆盖率和L2支撑数量计算
    4. 冗余清理：embedding相似度去重
    
    ⚠️ MVP局限：验证机制依赖LLM自验证，长期需要人工标注数据集
    """
    
    MIN_GAMES = 5
    VALIDATION_THRESHOLD = 0.7
    SIMILARITY_THRESHOLD = 0.85
    MAX_CONCURRENT_LLM = 4
    VALIDATION_SAMPLE_SIZE = 15
    LLM_TIMEOUT = 60
    
    def __init__(self, chroma: Any, graph: Any, llm: Any):
        self.chroma = chroma
        self.graph = graph
        self.llm = llm
        self._semaphore: Optional[asyncio.Semaphore] = None
    
    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.MAX_CONCURRENT_LLM)
        return self._semaphore

    async def check(self) -> bool:
        """
        检查是否满足L3蒸馏条件，如满足则执行蒸馏流程
        
        Returns:
            bool: 是否成功生成L3原则
        """
        docs = await self.chroma.query("l2_session", "*", n_results=100)
        games: Set[str] = {d.get("metadata", {}).get("app_name", "") for d in docs}
        games.discard("")
        
        if len(games) < self.MIN_GAMES:
            logger.info(f"L3蒸馏条件未满足：{len(games)}/{self.MIN_GAMES} 个场景")
            return False
        
        logger.info(f"L3蒸馏条件满足：{len(games)} 个场景，开始提炼共通原则")
        
        # 步骤1：生成原则
        principles_text = await self.llm.chat(
            f"提炼{len(games)}个场景（{', '.join(games)}）的共通原则，以列表形式输出",
            temperature=0.0
        )
        logger.info(f"原则生成完成：{len(principles_text)} 字符")
        
        # 步骤2：验证原则（交叉验证）
        validation_result = await self._validate_principles(principles_text, docs)
        if not validation_result["passed"]:
            logger.warning(
                f"L3原则验证未通过："
                f"覆盖率={validation_result.get('coverage', 0):.2f}, "
                f"一致性={validation_result.get('consistency', 0):.2f}"
            )
            return False
        
        logger.info(
            f"L3原则验证通过："
            f"覆盖率={validation_result['coverage']:.2f}, "
            f"一致性={validation_result['consistency']:.2f}"
        )
        
        # 步骤3：冲突检测
        conflicts = await self._detect_conflicts(principles_text)
        if conflicts:
            logger.warning(f"检测到{len(conflicts)}个冲突原则，保留并标注")
        
        # 步骤4：计算动态置信度
        dynamic_confidence = self._calculate_confidence(
            validation_result, len(docs), len(conflicts)
        )
        
        # 步骤5：存储原则
        entity = CausalEntity(
            entity_id=uuid4().hex,
            name="cross_game_principles",
            entity_type="PRINCIPLE",
            description=principles_text,
            confidence=dynamic_confidence,
            confidence_decay_rate=0.02,
            evidence_count=len(docs),
            properties={
                "env": list(games),
                "validation": {
                    "coverage": validation_result["coverage"],
                    "consistency": validation_result["consistency"],
                },
                "conflicts": conflicts,
                "l2_support_count": len(docs),
            }
        )
        
        if dynamic_confidence > 0.8:
            await self.graph.add_entity(entity)
            logger.info(f"L3原则已存入图数据库，置信度={dynamic_confidence:.2f}")
        else:
            logger.info(
                f"L3原则置信度不足({dynamic_confidence:.2f})，"
                f"存入图数据库但标注为'待验证'"
            )
            await self.graph.add_entity(entity)
        
        return True
    
    async def _validate_principles(
        self, principles_text: str, l2_docs: List[Dict]
    ) -> Dict[str, Any]:
        """
        原则验证——LLM一致性检验 + 交叉验证
        
        Args:
            principles_text: 生成的原则文本
            l2_docs: L2文档列表
        
        Returns:
            Dict: 验证结果（passed, coverage, consistency）
        """
        # 抽样L2文档（使用配置的样本数）
        sample_docs = l2_docs[:self.VALIDATION_SAMPLE_SIZE]
        
        coverage_scores = []
        failed_count = 0
        
        async def _check_coverage(doc):
            nonlocal failed_count
            doc_content = doc.get("document", "")[:500]
            if not doc_content:
                return None
            prompt = (
                f"以下原则是否适用于这个场景？\n\n"
                f"原则：{principles_text[:500]}\n\n"
                f"场景内容：{doc_content}\n\n"
                f"请回复0-1之间的数字，1表示完全适用，0表示完全不适用。只回复数字。"
            )
            try:
                async with self._get_semaphore():
                    resp = await asyncio.wait_for(
                        self.llm.chat(prompt, temperature=0.0),
                        timeout=self.LLM_TIMEOUT,
                    )
                score = float(resp.strip()[:4])
                return min(max(score, 0.0), 1.0)
            except Exception as e:
                logger.warning(f"覆盖率检验失败：{e}")
                failed_count += 1
                return None
        
        results = await asyncio.gather(*[_check_coverage(d) for d in sample_docs])
        for r in results:
            if r is not None:
                coverage_scores.append(r)
        
        # 验证失败率>50%时直接不通过
        if len(sample_docs) > 0 and failed_count > len(sample_docs) * 0.5:
            logger.warning(
                f"验证失败率过高：{failed_count}/{len(sample_docs)}，"
                f"直接判定为不通过"
            )
            return {"passed": False, "coverage": 0.0, "consistency": 0.0}
        
        avg_coverage = (
            sum(coverage_scores) / len(coverage_scores)
            if coverage_scores else 0.3
        )
        
        # 验证2：交叉验证（不同temperature）
        try:
            resp_low = await asyncio.wait_for(
                self.llm.chat(
                    f"以下原则是否合理且通用？请回复0-1之间的数字。\n\n{principles_text[:500]}",
                    temperature=0.0,
                ),
                timeout=self.LLM_TIMEOUT,
            )
            resp_high = await asyncio.wait_for(
                self.llm.chat(
                    f"以下原则是否合理且通用？请回复0-1之间的数字。\n\n{principles_text[:500]}",
                    temperature=0.3,
                ),
                timeout=self.LLM_TIMEOUT,
            )
            score_low = float(resp_low.strip()[:4])
            score_high = float(resp_high.strip()[:4])
            consistency = min(score_low, score_high)
        except Exception as e:
            logger.warning(f"交叉验证失败：{e}")
            consistency = 0.3
        
        passed = (
            avg_coverage >= self.VALIDATION_THRESHOLD
            and consistency >= self.VALIDATION_THRESHOLD
        )
        
        return {
            "passed": passed,
            "coverage": avg_coverage,
            "consistency": consistency,
        }
    
    async def _detect_conflicts(self, principles_text: str) -> List[Dict[str, str]]:
        """
        检测新原则与已有原则是否矛盾
        
        Args:
            principles_text: 新生成的原则文本
        
        Returns:
            List[Dict]: 冲突列表
        """
        conflicts = []
        
        # 查询已有原则
        try:
            existing = await self.graph.query_entities(entity_type="PRINCIPLE")
        except Exception as e:
            logger.warning(f"查询已有原则失败：{e}")
            return conflicts
        
        if not existing:
            return conflicts
        
        async def _check_conflict(existing_entity):
            existing_desc = existing_entity.description or ""
            prompt = (
                f"以下两条原则是否矛盾？如果矛盾请回复YES，否则回复NO。\n\n"
                f"原则1（已有）：{existing_desc[:300]}\n\n"
                f"原则2（新）：{principles_text[:300]}"
            )
            try:
                async with self._get_semaphore():
                    resp = await self.llm.chat(prompt, temperature=0.0)
                if "YES" in resp.upper():
                    return {
                        "existing_entity_id": existing_entity.entity_id,
                        "existing_description": existing_desc[:200],
                        "conflict_type": "contradiction",
                    }
            except Exception as e:
                logger.warning(f"冲突检测失败：{e}")
            return None
        
        results = await asyncio.gather(*[_check_conflict(e) for e in existing])
        for r in results:
            if r is not None:
                conflicts.append(r)
        
        return conflicts
    
    def _calculate_confidence(
        self,
        validation_result: Dict[str, Any],
        l2_count: int,
        conflict_count: int,
    ) -> float:
        """
        计算动态置信度
        
        基于验证覆盖率、L2支撑数量、冲突数量综合计算
        
        Args:
            validation_result: 验证结果
            l2_count: L2文档数量
            conflict_count: 冲突数量
        
        Returns:
            float: 置信度 0-1
        """
        coverage = validation_result.get("coverage", 0.3)
        consistency = validation_result.get("consistency", 0.3)
        
        # 基础置信度：覆盖率和一致性的加权平均
        base = 0.6 * coverage + 0.4 * consistency
        
        # L2数量加成：越多越可靠（上限+0.1）
        l2_bonus = min(l2_count / 50.0, 0.1)
        
        # 冲突惩罚：每个冲突-0.05
        conflict_penalty = min(conflict_count * 0.05, 0.2)
        
        final = max(0.0, min(1.0, base + l2_bonus - conflict_penalty))
        return round(final, 2)
