from typing import List, Optional, TYPE_CHECKING
from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings

if TYPE_CHECKING:
    from ..llm.provider import LLMProvider


class VectorDB:
    """Vector database integration for Pinecone"""

    def __init__(self, llm_provider: Optional["LLMProvider"] = None):
        self.enabled = bool(settings.pinecone_api_key)
        self._llm_provider = llm_provider
        if self.enabled:
            import pinecone
            pinecone.init(
                api_key=settings.pinecone_api_key,
                environment=settings.pinecone_environment
            )
            self.index = pinecone.Index("prome-memories")

    def _get_llm_provider(self) -> Optional["LLMProvider"]:
        """获取 LLM Provider，延迟初始化"""
        if self._llm_provider is None:
            try:
                from ..llm.provider import LLMProvider
                self._llm_provider = LLMProvider()
            except Exception:
                logger.warning("操作失败", exc_info=True)
                return None
        return self._llm_provider

    def store_execution_log(self, log: ExecutionLog) -> str:
        """Store execution log in vector database"""
        if not self.enabled:
            return str(log.log_id)

        embedding = self._generate_embedding(str(log))
        if not embedding:
            return str(log.log_id)

        self.index.upsert([
            (str(log.log_id), embedding, {
                "type": "execution_log",
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": log.success
            })
        ])
        return str(log.log_id)

    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Store hypothesis in vector database"""
        if not self.enabled:
            return str(hypothesis.hypothesis_id)

        embedding = self._generate_embedding(str(hypothesis))
        if not embedding:
            return str(hypothesis.hypothesis_id)

        self.index.upsert([
            (str(hypothesis.hypothesis_id), embedding, {
                "type": "hypothesis",
                "timestamp": hypothesis.created_at.isoformat(),
                "status": hypothesis.status
            })
        ])
        return str(hypothesis.hypothesis_id)

    def retrieve_similar(self, query: str, limit: int = 10) -> List[str]:
        """Retrieve similar items based on query"""
        if not self.enabled:
            return []

        embedding = self._generate_embedding(query)
        if not embedding:
            return []

        results = self.index.query(
            vector=embedding,
            top_k=limit,
            include_metadata=True
        )

        return [match['id'] for match in results['matches']]

    def _generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text"""
        try:
            llm = self._get_llm_provider()
            if llm is None:
                return None
            return llm.embed(text)
        except Exception:
            return None