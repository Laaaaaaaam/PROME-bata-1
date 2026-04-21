"""
生产级 ChromaDB 向量数据库实现
支持错误案例和网页学习知识的存储和检索
"""
import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import uuid4
import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions

from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings

logger = logging.getLogger(__name__)


class ChromaVectorDB:
    """
    基于ChromaDB的生产级向量数据库
    专门用于错误案例的存储和检索
    """
    
    def __init__(self, persist_directory: str = "data/chroma_db"):
        """
        初始化ChromaDB向量数据库
        
        Args:
            persist_directory: 数据持久化目录
        """
        self.persist_directory = persist_directory
        
        try:
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            self.embedding_function = self._init_embedding_function()
            
            self.error_collection = self._get_or_create_collection_safe(
                name="error_cases",
                metadata={"description": "错误案例存储集合"}
            )
            
            self.success_collection = self._get_or_create_collection_safe(
                name="success_cases",
                metadata={"description": "成功案例存储集合"}
            )
            
            self.hypothesis_collection = self._get_or_create_collection_safe(
                name="hypotheses",
                metadata={"description": "假设存储集合"}
            )
            
            logger.info(f"ChromaDB初始化成功，持久化目录: {persist_directory}")
            
        except Exception as e:
            logger.error(f"ChromaDB初始化失败: {e}")
            raise
    
    def _init_embedding_function(self):
        """
        初始化嵌入函数，优先使用本地模型，失败时降级到默认函数
        """
        try:
            os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
            os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
            
            try:
                import sentence_transformers
                local_model_path = os.path.expanduser(
                    "~/.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2"
                )
                if os.path.exists(local_model_path):
                    logger.info("使用本地缓存的SentenceTransformer模型")
                    return embedding_functions.SentenceTransformerEmbeddingFunction(
                        model_name="all-MiniLM-L6-v2"
                    )
            except ImportError:
                pass
            
            logger.info("使用ChromaDB默认嵌入函数")
            return embedding_functions.DefaultEmbeddingFunction()
            
        except Exception as e:
            logger.warning(f"嵌入函数初始化失败，使用默认: {e}")
            return embedding_functions.DefaultEmbeddingFunction()
    
    def _get_or_create_collection_safe(self, name: str, metadata: dict):
        """
        安全地获取或创建集合，处理嵌入函数冲突
        """
        try:
            return self.client.get_or_create_collection(
                name=name,
                embedding_function=self.embedding_function,
                metadata=metadata
            )
        except ValueError as e:
            if "embedding function" in str(e).lower():
                logger.warning(f"嵌入函数冲突，使用已存在的集合配置: {name}")
                return self.client.get_or_create_collection(
                    name=name,
                    metadata=metadata
                )
            raise
    
    def store_error_case(self, log: ExecutionLog) -> str:
        """
        存储错误案例到向量数据库
        
        Args:
            log: 执行日志
            
        Returns:
            案例ID
        """
        try:
            error_text = self._create_error_text(log)
            
            metadata = {
                "log_id": str(log.log_id),
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": str(log.success),
                "error_type": self._extract_error_type(log.error_delta),
                "parameters": str(log.action.parameters)
            }
            
            self.error_collection.add(
                documents=[error_text],
                metadatas=[metadata],
                ids=[str(log.log_id)]
            )
            
            logger.info(f"成功存储错误案例: {log.log_id}")
            return str(log.log_id)
            
        except Exception as e:
            logger.error(f"存储错误案例失败: {e}")
            raise
    
    def store_success_case(self, log: ExecutionLog) -> str:
        """
        存储成功案例到向量数据库
        
        Args:
            log: 执行日志
            
        Returns:
            案例ID
        """
        try:
            success_text = self._create_success_text(log)
            
            metadata = {
                "log_id": str(log.log_id),
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": str(log.success),
                "parameters": str(log.action.parameters)
            }
            
            self.success_collection.add(
                documents=[success_text],
                metadatas=[metadata],
                ids=[str(log.log_id)]
            )
            
            logger.info(f"成功存储成功案例: {log.log_id}")
            return str(log.log_id)
            
        except Exception as e:
            logger.error(f"存储成功案例失败: {e}")
            raise
    
    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """
        存储假设到向量数据库
        
        Args:
            hypothesis: 假设对象
            
        Returns:
            假设ID
        """
        try:
            hypothesis_text = self._create_hypothesis_text(hypothesis)
            
            metadata = {
                "hypothesis_id": str(hypothesis.hypothesis_id),
                "timestamp": hypothesis.created_at.isoformat(),
                "status": hypothesis.status,
                "problem_statement": hypothesis.problem_statement
            }
            
            self.hypothesis_collection.add(
                documents=[hypothesis_text],
                metadatas=[metadata],
                ids=[str(hypothesis.hypothesis_id)]
            )
            
            logger.info(f"成功存储假设: {hypothesis.hypothesis_id}")
            return str(hypothesis.hypothesis_id)
            
        except Exception as e:
            logger.error(f"存储假设失败: {e}")
            raise
    
    def retrieve_similar_errors(
        self, 
        error_description: str, 
        skill_name: Optional[str] = None,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似的错误案例
        
        Args:
            error_description: 错误描述
            skill_name: 技能名称（可选，用于过滤）
            n_results: 返回结果数量
            
        Returns:
            相似错误案例列表
        """
        try:
            where_filter = None
            if skill_name:
                where_filter = {"skill_name": skill_name}
            
            results = self.error_collection.query(
                query_texts=[error_description],
                n_results=n_results,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )
            
            similar_errors = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    similar_errors.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(similar_errors)} 个相似错误案例")
            return similar_errors
            
        except Exception as e:
            logger.error(f"检索相似错误失败: {e}")
            return []
    
    def retrieve_successful_solutions(
        self, 
        skill_name: str,
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        检索成功的解决方案
        
        Args:
            skill_name: 技能名称
            n_results: 返回结果数量
            
        Returns:
            成功案例列表
        """
        try:
            results = self.success_collection.query(
                query_texts=[f"successful execution of {skill_name}"],
                n_results=n_results,
                where={"skill_name": skill_name},
                include=["documents", "metadatas", "distances"]
            )
            
            successful_cases = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    successful_cases.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(successful_cases)} 个成功案例")
            return successful_cases
            
        except Exception as e:
            logger.error(f"检索成功案例失败: {e}")
            return []
    
    def retrieve_similar_hypotheses(
        self, 
        problem_description: str,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似的假设
        
        Args:
            problem_description: 问题描述
            n_results: 返回结果数量
            
        Returns:
            相似假设列表
        """
        try:
            results = self.hypothesis_collection.query(
                query_texts=[problem_description],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )
            
            similar_hypotheses = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    similar_hypotheses.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(similar_hypotheses)} 个相似假设")
            return similar_hypotheses
            
        except Exception as e:
            logger.error(f"检索相似假设失败: {e}")
            return []
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """
        更新假设状态
        
        Args:
            hypothesis_id: 假设ID
            status: 新状态
            
        Returns:
            是否成功
        """
        try:
            results = self.hypothesis_collection.get(
                ids=[hypothesis_id],
                include=["documents", "metadatas"]
            )
            
            if results['documents']:
                metadata = results['metadatas'][0]
                metadata['status'] = status
                
                self.hypothesis_collection.update(
                    ids=[hypothesis_id],
                    metadatas=[metadata]
                )
                
                logger.info(f"成功更新假设状态: {hypothesis_id} -> {status}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新假设状态失败: {e}")
            return False
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """
        获取错误统计信息
        
        Returns:
            统计信息字典
        """
        try:
            error_count = self.error_collection.count()
            success_count = self.success_collection.count()
            hypothesis_count = self.hypothesis_collection.count()
            
            return {
                "total_errors": error_count,
                "total_successes": success_count,
                "total_hypotheses": hypothesis_count,
                "error_rate": error_count / (error_count + success_count) if (error_count + success_count) > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}
    
    def _create_error_text(self, log: ExecutionLog) -> str:
        """创建错误案例的文本表示"""
        return f"""
        错误案例:
        技能: {log.action.skill_name}
        参数: {log.action.parameters}
        预期结果: {log.expected_outcome}
        实际结果: {log.actual_feedback}
        错误信息: {log.error_delta}
        时间: {log.timestamp.isoformat()}
        """
    
    def _create_success_text(self, log: ExecutionLog) -> str:
        """创建成功案例的文本表示"""
        return f"""
        成功案例:
        技能: {log.action.skill_name}
        参数: {log.action.parameters}
        预期结果: {log.expected_outcome}
        实际结果: {log.actual_feedback}
        时间: {log.timestamp.isoformat()}
        """
    
    def _create_hypothesis_text(self, hypothesis: Hypothesis) -> str:
        """创建假设的文本表示"""
        return f"""
        假设:
        问题陈述: {hypothesis.problem_statement}
        提议方案: {hypothesis.proposed_solution}
        预期改进: {hypothesis.expected_improvement}
        状态: {hypothesis.status}
        创建时间: {hypothesis.created_at.isoformat()}
        """
    
    def _extract_error_type(self, error_delta: Optional[str]) -> str:
        """提取错误类型"""
        if not error_delta:
            return "unknown"
        
        error_lower = error_delta.lower()
        
        if "timeout" in error_lower:
            return "timeout"
        elif "parameter" in error_lower or "invalid" in error_lower:
            return "parameter_error"
        elif "not found" in error_lower:
            return "not_found"
        elif "permission" in error_lower or "access" in error_lower:
            return "permission_error"
        elif "connection" in error_lower or "network" in error_lower:
            return "network_error"
        else:
            return "unknown"
    
    def clear_all(self):
        """清空所有数据"""
        try:
            self.client.delete_collection("error_cases")
            self.client.delete_collection("success_cases")
            self.client.delete_collection("hypotheses")
            
            self.error_collection = self.client.get_or_create_collection(
                name="error_cases",
                embedding_function=self.embedding_function
            )
            self.success_collection = self.client.get_or_create_collection(
                name="success_cases",
                embedding_function=self.embedding_function
            )
            self.hypothesis_collection = self.client.get_or_create_collection(
                name="hypotheses",
                embedding_function=self.embedding_function
            )
            
            logger.info("已清空所有向量数据库集合")
            
        except Exception as e:
            logger.error(f"清空数据库失败: {e}")
            raise
    
    async def exists(self, collection_name: str, doc_id: str) -> bool:
        """
        检查文档是否存在
        
        Args:
            collection_name: 集合名称
            doc_id: 文档ID
            
        Returns:
            是否存在
        """
        try:
            collection = self._get_collection(collection_name)
            if collection is None:
                return False
            
            result = collection.get(ids=[doc_id])
            return len(result['ids']) > 0
            
        except Exception as e:
            logger.debug(f"检查文档存在失败: {e}")
            return False
    
    async def query(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        查询集合
        
        Args:
            collection_name: 集合名称
            query_text: 查询文本
            n_results: 返回结果数量
            
        Returns:
            查询结果列表
        """
        try:
            collection = self._get_collection(collection_name)
            if collection is None:
                return []
            
            results = collection.query(
                query_texts=[query_text],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )
            
            items = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    items.append({
                        "id": results['ids'][0][i] if results['ids'] else "",
                        "document": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "distance": results['distances'][0][i] if results['distances'] else 0
                    })
            
            return items
            
        except Exception as e:
            logger.error(f"查询失败: {e}")
            return []
    
    async def add(
        self,
        collection_name: str,
        document: str,
        metadata: Dict[str, Any],
        doc_id: str
    ) -> bool:
        """
        添加文档到集合
        
        Args:
            collection_name: 集合名称
            document: 文档内容
            metadata: 元数据
            doc_id: 文档ID
            
        Returns:
            是否成功
        """
        try:
            collection = self._get_or_create_collection_for_distillation(collection_name)
            
            collection.add(
                documents=[document],
                metadatas=[metadata],
                ids=[doc_id]
            )
            
            logger.info(f"成功添加文档到 {collection_name}: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            return False
    
    def _get_collection(self, name: str):
        """获取集合（用于蒸馏系统）"""
        collection_map = {
            "error_cases": self.error_collection,
            "success_cases": self.success_collection,
            "hypotheses": self.hypothesis_collection,
            "l1_room": None,
            "l2_session": None,
            "l3_cross_game": None
        }
        
        if name in collection_map:
            collection = collection_map[name]
            if collection is not None:
                return collection
        
        try:
            return self.client.get_collection(name=name)
        except Exception:
            logger.warning("获取集合失败", exc_info=True)
            return None
    
    def _get_or_create_collection_for_distillation(self, name: str):
        """获取或创建集合（用于蒸馏系统）"""
        try:
            return self.client.get_or_create_collection(
                name=name,
                metadata={"description": f"蒸馏系统集合：{name}"}
            )
        except Exception as e:
            logger.error(f"获取或创建集合失败：{e}")
            raise
    
    # ==================== 网页学习知识存储 ====================
    
    async def store_knowledge(
        self,
        knowledge: Dict[str, Any],
        source_url: str,
        domain: str = "general"
    ) -> List[str]:
        """
        存储知识到向量数据库
        
        Args:
            knowledge: 知识字典（包含 key_concepts, facts, relations 等）
            source_url: 来源 URL
            domain: 领域（如 game, tutorial 等）
            
        Returns:
            文档 ID 列表
        """
        try:
            documents = []
            metadatas = []
            ids = []
            
            # 存储关键概念
            for concept in knowledge.get("key_concepts", []):
                doc_id = f"concept_{uuid4().hex[:8]}"
                documents.append(f"{concept['name']}: {concept['definition']}")
                metadatas.append({
                    "type": "concept",
                    "source": source_url,
                    "domain": domain,
                    "importance": concept.get("importance", 0.5),
                    "timestamp": datetime.utcnow().isoformat()
                })
                ids.append(doc_id)
            
            # 存储事实
            for fact in knowledge.get("facts", []):
                doc_id = f"fact_{uuid4().hex[:8]}"
                documents.append(fact)
                metadatas.append({
                    "type": "fact",
                    "source": source_url,
                    "domain": domain,
                    "timestamp": datetime.utcnow().isoformat()
                })
                ids.append(doc_id)
            
            # 批量添加到 ChromaDB
            if documents:
                self.web_knowledge_collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
                logger.info(f"成功存储 {len(documents)} 条网页学习知识")
            
            return ids
            
        except Exception as e:
            logger.error(f"存储网页知识失败：{e}")
            return []
    
    async def retrieve_knowledge(
        self,
        query: str,
        domain: Optional[str] = None,
        knowledge_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索知识
        
        Args:
            query: 查询文本
            domain: 领域过滤（可选）
            knowledge_type: 知识类型过滤（concept/fact）
            top_k: 返回结果数量
            
        Returns:
            知识列表
        """
        try:
            # 构建过滤条件 - ChromaDB 需要特定格式
            where = None
            if domain and knowledge_type:
                where = {"$and": [{"domain": domain}, {"type": knowledge_type}]}
            elif domain:
                where = {"domain": domain}
            elif knowledge_type:
                where = {"type": knowledge_type}
            
            # 执行查询
            results = self.web_knowledge_collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"]
            )
            
            # 格式化返回
            knowledge_items = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    knowledge_items.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(knowledge_items)} 条网页知识")
            return knowledge_items
            
        except Exception as e:
            logger.error(f"检索网页知识失败：{e}")
            return []
    
    async def search_knowledge_by_concept(
        self,
        concept_name: str,
        domain: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        按概念名称搜索知识
        
        Args:
            concept_name: 概念名称
            domain: 领域过滤
            
        Returns:
            相关知识列表
        """
        query = f"什么是 {concept_name}"
        return await self.retrieve_knowledge(
            query=query,
            domain=domain,
            knowledge_type="concept",
            top_k=5
        )
    
    async def get_knowledge_statistics(
        self,
        domain: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取知识统计信息
        
        Args:
            domain: 领域过滤
            
        Returns:
            统计信息字典
        """
        try:
            # 获取集合元数据
            count = self.web_knowledge_collection.count()
            
            # 按类型统计
            concept_count = 0
            fact_count = 0
            
            # 注意：ChromaDB 不支持直接的 count 查询，需要获取所有元数据
            # 这里简化处理，实际应用中可以使用分页查询
            stats = {
                "total": count,
                "concepts": concept_count,
                "facts": fact_count,
                "domain": domain or "all"
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"获取知识统计失败：{e}")
            return {"total": 0, "error": str(e)}
    
    # ==================== 网页学习知识存储 ====================
    
    def __init__(self, persist_directory: str = "data/chroma_db"):
        """
        初始化 ChromaDB 向量数据库
        
        Args:
            persist_directory: 数据持久化目录
        """
        self.persist_directory = persist_directory
        
        try:
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            self.embedding_function = self._init_embedding_function()
            
            self.error_collection = self._get_or_create_collection_safe(
                name="error_cases",
                metadata={"description": "错误案例存储集合"}
            )
            
            self.success_collection = self._get_or_create_collection_safe(
                name="success_cases",
                metadata={"description": "成功案例存储集合"}
            )
            
            self.hypothesis_collection = self._get_or_create_collection_safe(
                name="hypotheses",
                metadata={"description": "假设存储集合"}
            )
            
            # 网页学习知识集合
            self.web_knowledge_collection = self._get_or_create_collection_safe(
                name="web_knowledge",
                metadata={"description": "网页学习知识库"}
            )
            
            logger.info(f"ChromaDB 初始化成功，持久化目录：{persist_directory}")
            
        except Exception as e:
            logger.error(f"ChromaDB 初始化失败：{e}")
            raise
