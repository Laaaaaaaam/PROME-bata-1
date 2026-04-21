import asyncio
import json
import logging
import re
from typing import Any, Optional, List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

LLM_TIMEOUT = 90
MAX_RETRIES = 3


def parse_bullet_lines(text: str, prefixes: tuple = ("-", "*")) -> List[str]:
    """
    容错解析 LLM 返回的 bullet-list 行。
    支持多种前缀和多余空白。
    """
    if not text:
        return []
    lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        if any(stripped.startswith(p) for p in prefixes):
            cleaned = re.sub(r"^[-*]\s*", "", stripped).strip()
            if cleaned:
                lines.append(cleaned)
    return lines


class L0L1:
    """
    L0 到 L1 蒸馏器
    
    从原始执行日志 (L0) 提炼经验教训 (L1)，包括：
    - 成功经验提炼
    - 失败模式提取
    - 最佳实践生成
    """
    
    def __init__(self, store: Any, chroma: Any, llm: Any):
        self.s = store
        self.c = chroma
        self.l = llm
        self._distill_lock = asyncio.Lock()
        logger.info("L0L1 蒸馏器初始化完成")

    async def distill(self, sid: str, env: List[str], app_name: str = "unknown") -> Optional[str]:
        doc_id = f"l1_{sid[:12]}"
        async with self._distill_lock:
            if await self.c.exists("l1_room", doc_id):
                logger.debug(f"L1 文档已存在：{doc_id}")
                return doc_id
        
            logs = await self.s.get_logs(sid, "L0")
            if not logs:
                logger.warning(f"未找到 L0 日志：{sid}")
                return None
            
            # 分离成功和失败日志
            success_logs = [log for log in logs if log.get('success', False)]
            failure_logs = [log for log in logs if not log.get('success', False)]
            
            logger.info(
                f"蒸馏 L0→L1: 总日志={len(logs)}, "
                f"成功={len(success_logs)}, 失败={len(failure_logs)}"
            )
            
            # 提炼成功经验
            facts = await self._extract_lessons(success_logs)
            
            # 提取失败模式（新增）
            failure_patterns = []
            if failure_logs:
                failure_patterns = await self._extract_failure_patterns(failure_logs)
                logger.info(f"提取失败模式：{len(failure_patterns)} 个")
            
            # 生成最佳实践（新增）
            best_practices = []
            if success_logs:
                best_practices = await self._generate_best_practices(success_logs)
                logger.info(f"生成最佳实践：{len(best_practices)} 个")
            
            # 合并所有内容
            all_content = facts + failure_patterns + best_practices
            
            if not all_content:
                logger.warning(f"未能从日志中提取任何内容：{sid}")
                return None
            
            resolved_app_name = app_name or next((e for e in env if e not in {"digital", "windows"}), "unk")
            meta = {
                "level": "L1",
                "state_id": sid,
                "app_name": resolved_app_name,
                "sources": json.dumps([l['id'] for l in logs])[:900],
                "confidence": 0.9,
                "success_count": len(success_logs),
                "failure_count": len(failure_logs),
                "pattern_count": len(failure_patterns),
                "practice_count": len(best_practices)
            }
            
            await self.c.add("l1_room", "\n".join(all_content), meta, doc_id)
            logger.info(f"L1 蒸馏完成：{doc_id}")
            
            return doc_id

    async def _extract_lessons(self, success_logs: List[Dict]) -> List[str]:
        """从成功日志中提取经验教训"""
        if not success_logs:
            return []
        
        content = "\n".join(log.get('content', str(log))[:500] for log in success_logs[:10])
        prompt = (
            f"以下是在场景中成功执行的{len(success_logs)}条日志记录。\n"
            f"请从中提炼可复用的经验教训。\n"
            f"要求：\n"
            f"1. 列出3-5条关键决策点\n"
            f"2. 列出导致成功的关键条件\n"
            f"3. 每条经验以'- '开头\n\n"
            f"日志内容：\n{content}"
        )
        
        resp = await self._chat_with_retry(prompt, temperature=0.3)
        if resp is None:
            return []
        return parse_bullet_lines(resp)

    async def _extract_failure_patterns(self, failure_logs: List[Dict]) -> List[str]:
        """从失败日志中提取应避免的模式"""
        if not failure_logs:
            return []
        
        failure_reasons = []
        for log in failure_logs[:10]:
            error = log.get('error', '未知错误')
            context = log.get('content', '')[:200]
            failure_reasons.append(f"错误：{error}\n上下文：{context}")
        
        if not failure_reasons:
            return []
        
        failure_content = "\n\n".join(failure_reasons)
        
        prompt = (
            f"以下是{len(failure_reasons)}个失败案例的记录。\n"
            f"请从中提取应避免的模式，帮助未来在类似场景中避免重蹈覆辙。\n"
            f"要求：\n"
            f"1. 分析每个失败的根本原因\n"
            f"2. 列出3-5条应避免的操作模式\n"
            f"3. 每条以'- 避免：'开头\n\n"
            f"失败记录：\n{failure_content}"
        )
        
        resp = await self._chat_with_retry(prompt, temperature=0.3)
        if resp is None:
            return []
        
        patterns = []
        for line in parse_bullet_lines(resp):
            if line.startswith("避免："):
                patterns.append(f"- {line}")
            else:
                patterns.append(f"- 避免：{line}")
        
        logger.info(f"成功提取 {len(patterns)} 个失败模式")
        return patterns

    async def _generate_best_practices(self, success_logs: List[Dict]) -> List[str]:
        """从成功案例中生成最佳实践"""
        if not success_logs:
            return []
        
        success_examples = []
        for log in success_logs[:10]:
            content = log.get('content', '')[:300]
            action = log.get('action', {})
            success_examples.append(f"操作：{action}\n结果：{content}")
        
        if not success_examples:
            return []
        
        success_content = "\n\n".join(success_examples)
        
        prompt = (
            f"以下是{len(success_examples)}个成功案例的操作和结果。\n"
            f"请从中总结最佳实践建议。\n"
            f"要求：\n"
            f"1. 提炼可复用的操作模式\n"
            f"2. 列出3-5条最佳实践\n"
            f"3. 每条以'- 建议：'开头\n\n"
            f"案例内容：\n{success_content}"
        )
        
        resp = await self._chat_with_retry(prompt, temperature=0.3)
        if resp is None:
            return []
        
        practices = []
        for line in parse_bullet_lines(resp):
            if line.startswith("建议："):
                practices.append(f"- {line}")
            else:
                practices.append(f"- 建议：{line}")
        
        logger.info(f"成功生成 {len(practices)} 个最佳实践")
        return practices

    async def _chat_with_retry(self, prompt: str, temperature: float = 0.3) -> Optional[str]:
        """带指数退避重试的 LLM 调用"""
        last_err = None
        for attempt in range(MAX_RETRIES):
            try:
                resp = await asyncio.wait_for(
                    self.l.chat(prompt, temperature=temperature),
                    timeout=LLM_TIMEOUT,
                )
                return resp
            except asyncio.TimeoutError:
                last_err = TimeoutError(f"LLM调用超时 ({LLM_TIMEOUT}s, attempt {attempt+1}/{MAX_RETRIES})")
                logger.warning(str(last_err))
            except Exception as e:
                last_err = e
                logger.warning(f"LLM调用失败 (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            
            if attempt < MAX_RETRIES - 1:
                delay = 2 ** attempt
                await asyncio.sleep(delay)
        
        logger.error(f"LLM调用最终失败: {last_err}")
        return None

    async def distill_with_failures(
        self, 
        sid: str, 
        env: List[str], 
        failure_reasons: List[str],
        app_name: str = "unknown"
    ) -> Optional[str]:
        """
        带失败分析的蒸馏方法
        
        Args:
            sid: 状态 ID
            env: 环境列表
            failure_reasons: 失败原因列表
            app_name: 应用名称
        
        Returns:
            Optional[str]: 文档 ID
        """
        doc_id = f"l1_{sid[:12]}"
        if await self.c.exists("l1_room", doc_id):
            return doc_id
        
        logs = await self.s.get_logs(sid, "L0")
        if not logs:
            return None
        
        # 提炼经验教训
        facts = await self._extract_lessons(logs)
        
        # 分析失败原因
        failure_patterns = []
        if failure_reasons:
            failure_patterns = await self._analyze_failure_reasons(failure_reasons)
        
        # 合并内容
        all_content = facts + failure_patterns
        
        if not all_content:
            return None
        
        resolved_app_name = app_name or next((e for e in env if e not in {"digital", "windows"}), "unk")
        meta = {
            "level": "L1",
            "state_id": sid,
            "app_name": resolved_app_name,
            "sources": json.dumps([l['id'] for l in logs])[:900],
            "confidence": 0.9,
            "has_failure_analysis": len(failure_reasons) > 0
        }
        
        await self.c.add("l1_room", "\n".join(all_content), meta, doc_id)
        return doc_id

    async def _analyze_failure_reasons(self, failure_reasons: List[str]) -> List[str]:
        """分析失败原因并生成模式"""
        if not failure_reasons:
            return []
        
        prompt = f"分析以下失败原因并总结模式:\n\n"
        prompt += "\n\n".join(failure_reasons[:10])
        prompt += "\n\n请以'- 模式：...'格式总结失败模式"
        
        resp = await self._chat_with_retry(prompt, temperature=0.3)
        if resp is None:
            return []
        
        patterns = []
        for line in parse_bullet_lines(resp):
            if line.startswith("模式："):
                patterns.append(f"- {line}")
            else:
                patterns.append(f"- 模式：{line}")
        
        return patterns
