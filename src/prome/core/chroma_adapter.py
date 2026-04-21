"""
Chroma 向量数据库适配层

将真实的 chromadb.PersistentClient 适配为蒸馏系统期望的接口：
- exists(collection, doc_id) -> bool
- query(collection, query_text, n_results, where) -> List[Dict]
- add(collection, content, meta, doc_id) -> None
"""
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ChromaAdapter:
    """
    Chroma 适配器
    
    将真实的 Chroma Client 包装为蒸馏系统期望的简化接口。
    """
    
    def __init__(self, client: Any):
        """
        Args:
            client: chromadb.PersistentClient 实例
        """
        self._client = client
        self._collections: Dict[str, Any] = {}
    
    def _get_or_create_collection(self, collection_name: str) -> Any:
        """获取或创建集合"""
        if collection_name not in self._collections:
            self._collections[collection_name] = self._client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collections[collection_name]
    
    async def exists(self, collection: str, doc_id: str) -> bool:
        """
        检查文档是否存在
        
        Args:
            collection: 集合名称
            doc_id: 文档 ID
        
        Returns:
            文档是否存在
        """
        try:
            col = self._get_or_create_collection(collection)
            result = col.get(ids=[doc_id])
            return result is not None and len(result.get("ids", [])) > 0
        except Exception as e:
            logger.warning(f"Chroma exists check failed: {e}")
            return False
    
    async def add(self, collection: str, content: str, meta: Dict[str, Any], doc_id: str) -> None:
        """
        添加文档到集合
        
        Args:
            collection: 集合名称
            content: 文档内容
            meta: 元数据
            doc_id: 文档 ID
        """
        try:
            col = self._get_or_create_collection(collection)
            
            col.add(
                documents=[content],
                metadatas=[meta],
                ids=[doc_id],
            )
            
            logger.debug(f"Added document to {collection}: {doc_id}")
        except Exception as e:
            logger.error(f"Failed to add document to Chroma: {e}")
            raise
    
    async def query(
        self,
        collection: str,
        query_text: str,
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        查询集合中的文档
        
        Args:
            collection: 集合名称
            query_text: 查询文本（空字符串时返回所有文档）
            n_results: 返回结果数量
            where: 过滤条件
        
        Returns:
            文档列表，每个文档包含：
            - id: 文档 ID
            - document: 文档内容（字符串）
            - metadata: 元数据
        """
        try:
            col = self._get_or_create_collection(collection)
            
            # 当查询文本为空时，使用 get 代替 query
            if not query_text or query_text.strip() == "":
                results = col.get(limit=n_results)
            else:
                results = col.query(
                    query_texts=[query_text],
                    n_results=n_results,
                )
            
            docs = []
            if results and results.get("documents"):
                for i, doc_item in enumerate(results["documents"]):
                    # Chroma query 返回的 documents 是列表的列表，需要展平
                    if isinstance(doc_item, list):
                        doc_content = doc_item[0] if doc_item else ""
                    else:
                        doc_content = doc_item
                    
                    doc_dict = {
                        "id": results["ids"][i] if results.get("ids") else "",
                        "document": doc_content,
                        "metadata": results["metadatas"][i] if results.get("metadatas") else {},
                    }
                    docs.append(doc_dict)
            
            if where:
                docs = [d for d in docs if self._match_where(d.get("metadata", {}), where)]
            
            return docs
        except Exception as e:
            logger.error(f"Chroma query failed: {e}")
            return []
    
    def _match_where(self, metadata: Dict[str, Any], where: Dict[str, Any]) -> bool:
        """检查元数据是否匹配 where 条件"""
        for key, value in where.items():
            if key not in metadata:
                return False
            if metadata[key] != value:
                return False
        return True
    
    async def get_collection(self, collection: str) -> Any:
        """获取集合对象（用于调试）"""
        return self._get_or_create_collection(collection)
