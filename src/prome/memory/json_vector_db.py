import json
import os
from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime


class JSONVectorDB:
    """
    基于本地JSON文件的向量数据库
    用于存储和检索上下文信息，支持相似度查询
    """
    
    def __init__(self, db_path: str = "data/vector_db.json"):
        self.db_path = db_path
        self.data: Dict[str, Any] = {}
        self._ensure_db_file()
        self._load_db()
    
    def _ensure_db_file(self):
        """确保数据库文件存在"""
        os.makedirs(os.path.dirname(self.db_path) if os.path.dirname(self.db_path) else ".", exist_ok=True)
        if not os.path.exists(self.db_path):
            self.data = {
                "metadata": {
                    "created_at": datetime.utcnow().isoformat(),
                    "version": "1.0"
                },
                "vectors": []
            }
            self._save_db()
    
    def _load_db(self):
        """从JSON文件加载数据库"""
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        except Exception as e:
            print(f"加载数据库失败: {e}")
            self._ensure_db_file()
    
    def _save_db(self):
        """保存数据库到JSON文件"""
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存数据库失败: {e}")
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算两个向量的余弦相似度"""
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        
        dot_product = np.dot(vec1_np, vec2_np)
        norm1 = np.linalg.norm(vec1_np)
        norm2 = np.linalg.norm(vec2_np)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def _simple_embedding(self, text: str) -> List[float]:
        """
        简单的文本嵌入方法（基于字符频率）
        在实际应用中应使用专业的嵌入模型
        """
        embedding_dim = 128
        embedding = [0.0] * embedding_dim
        
        for i, char in enumerate(text):
            idx = ord(char) % embedding_dim
            embedding[idx] += 1.0
        
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = [x / norm for x in embedding]
        
        return embedding
    
    def store(self, item_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        存储向量到数据库
        
        Args:
            item_id: 项目ID
            content: 文本内容
            metadata: 元数据
            
        Returns:
            是否成功
        """
        try:
            embedding = self._simple_embedding(content)
            
            vector_entry = {
                "id": item_id,
                "content": content,
                "embedding": embedding,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat()
            }
            
            existing_ids = [v["id"] for v in self.data["vectors"]]
            if item_id in existing_ids:
                idx = existing_ids.index(item_id)
                self.data["vectors"][idx] = vector_entry
            else:
                self.data["vectors"].append(vector_entry)
            
            self._save_db()
            return True
        except Exception as e:
            print(f"存储向量失败: {e}")
            return False
    
    def retrieve_similar(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        检索相似的项目
        
        Args:
            query: 查询文本
            top_k: 返回的最相似项目数量
            
        Returns:
            相似项目列表，包含id、content、metadata和similarity
        """
        try:
            query_embedding = self._simple_embedding(query)
            
            similarities = []
            for vector_entry in self.data["vectors"]:
                similarity = self._cosine_similarity(query_embedding, vector_entry["embedding"])
                similarities.append({
                    "id": vector_entry["id"],
                    "content": vector_entry["content"],
                    "metadata": vector_entry["metadata"],
                    "similarity": similarity
                })
            
            similarities.sort(key=lambda x: x["similarity"], reverse=True)
            
            return similarities[:top_k]
        except Exception as e:
            print(f"检索失败: {e}")
            return []
    
    def get_by_id(self, item_id: str) -> Optional[Dict[str, Any]]:
        """
        根据ID获取项目
        
        Args:
            item_id: 项目ID
            
        Returns:
            项目数据或None
        """
        for vector_entry in self.data["vectors"]:
            if vector_entry["id"] == item_id:
                return vector_entry
        return None
    
    def delete(self, item_id: str) -> bool:
        """
        删除项目
        
        Args:
            item_id: 项目ID
            
        Returns:
            是否成功
        """
        try:
            self.data["vectors"] = [v for v in self.data["vectors"] if v["id"] != item_id]
            self._save_db()
            return True
        except Exception as e:
            print(f"删除失败: {e}")
            return False
    
    def clear(self) -> bool:
        """
        清空数据库
        
        Returns:
            是否成功
        """
        try:
            self.data["vectors"] = []
            self._save_db()
            return True
        except Exception as e:
            print(f"清空失败: {e}")
            return False
    
    def count(self) -> int:
        """
        获取数据库中的项目数量
        
        Returns:
            项目数量
        """
        return len(self.data["vectors"])
    
    def get_all(self) -> List[Dict[str, Any]]:
        """
        获取所有项目
        
        Returns:
            所有项目列表
        """
        return self.data["vectors"]
