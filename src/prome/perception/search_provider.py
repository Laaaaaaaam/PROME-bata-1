"""
搜索提供者 - 使用 Everything HTTP API
Everything HTTP 服务运行在 localhost:80
"""
import logging
import subprocess
import os
import urllib.request
import urllib.parse
import json
from typing import Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    path: str
    name: str
    type: str  # exe/lnk/file/folder
    confidence: float = 0.0


class SearchProvider:
    """
    搜索提供者 - 使用 Everything HTTP API
    
    Everything HTTP API 格式:
    http://localhost:80/?search=notepad&json=1&count=3
    """
    
    def __init__(self, http_url: str = "http://localhost:80/"):
        self.http_url = http_url.rstrip("/") + "/"
        self._available = False
    
    async def is_available(self) -> bool:
        """检查 Everything HTTP 服务是否可用"""
        if self._available:
            return True
        try:
            url = f"{self.http_url}?search=test&json=1&count=1"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if resp.status == 200:
                    self._available = True
                    logger.info("Everything HTTP service available")
                    return True
        except Exception as e:
            logger.warning(f"Everything HTTP service not available: {e}")
            self._available = False
        return self._available
    
    async def search_app(self, query: str, max_results: int = 3) -> List[SearchResult]:
        """
        搜索应用
        
        Args:
            query: 搜索词（如 "notepad"）
            max_results: 最大返回结果数
        
        Returns:
            搜索结果列表
        """
        if not await self.is_available():
            logger.warning("Everything HTTP not available, falling back to Windows search")
            return await self._windows_search(query, max_results)
        
        try:
            # Everything HTTP API 查询
            # 搜索 .exe 文件，使用精确名称匹配
            search_query = f"{query}.exe"
            url = f"{self.http_url}?search={urllib.parse.quote(search_query)}&json=1&count={max_results}&path_column=1&name_column=1"
            
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                if resp.status != 200:
                    return await self._windows_search(query, max_results)
                
                data = json.loads(resp.read().decode("utf-8"))
                
                results = []
                results_data = data.get("results", [])
                for item in results_data:
                    path = item.get("path", "")
                    name = item.get("name", "")
                    
                    if path and name:
                        full_path = os.path.join(path, name)
                        # 验证文件是否存在
                        if os.path.exists(full_path):
                            confidence = self._calculate_confidence(query, name, full_path)
                            file_type = self._get_file_type(name)
                            results.append(SearchResult(
                                path=full_path,
                                name=name,
                                type=file_type,
                                confidence=confidence,
                            ))
                
                # 按置信度排序
                results.sort(key=lambda r: r.confidence, reverse=True)
                return results[:max_results]
        
        except Exception as e:
            logger.error(f"Everything HTTP search error: {e}")
            return await self._windows_search(query, max_results)
    
    async def open_app(self, path: str) -> bool:
        """打开应用"""
        try:
            if os.path.exists(path):
                os.startfile(path)
                logger.info(f"Opened app: {path}")
                return True
            else:
                logger.warning(f"Path not found: {path}")
                return False
        except Exception as e:
            logger.error(f"Failed to open app {path}: {e}")
            return False
    
    def _calculate_confidence(self, query: str, name: str, path: str) -> float:
        """计算搜索结果的置信度"""
        score = 0.0
        query_lower = query.lower()
        name_lower = name.lower()
        name_without_ext = os.path.splitext(name)[0].lower()
        
        # 完全匹配
        if name_without_ext == query_lower:
            score = 1.0
        elif name_lower == query_lower:
            score = 0.95
        elif name_lower.startswith(query_lower):
            score = 0.8
        elif query_lower in name_lower:
            score = 0.6
        else:
            score = 0.3
        
        # 优先系统路径
        if "windows" in path.lower() and "system32" in path.lower():
            score = min(score + 0.1, 1.0)
        
        if "program files" in path.lower():
            score = min(score + 0.05, 1.0)
        
        return score
    
    def _get_file_type(self, name: str) -> str:
        """获取文件类型"""
        ext = os.path.splitext(name)[1].lower()
        type_map = {
            ".exe": "exe",
            ".bat": "exe",
            ".cmd": "exe",
            ".lnk": "lnk",
            ".msc": "exe",
            ".com": "exe",
        }
        return type_map.get(ext, "file")
    
    async def _windows_search(self, query: str, max_results: int) -> List[SearchResult]:
        """Windows where 命令备选搜索"""
        results = []
        try:
            result = subprocess.run(
                ["where", query],
                capture_output=True,
                text=True,
                timeout=5.0
            )
            
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    path = line.strip()
                    if path and os.path.exists(path):
                        name = os.path.basename(path)
                        confidence = self._calculate_confidence(query, name, path)
                        file_type = self._get_file_type(name)
                        results.append(SearchResult(
                            path=path,
                            name=name,
                            type=file_type,
                            confidence=confidence,
                        ))
        except Exception:
            pass
        
        results.sort(key=lambda r: r.confidence, reverse=True)
        return results[:max_results]
