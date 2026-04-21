"""
优化的LLM Provider
集成缓存机制和多模型路由，使用 zai-sdk
"""
from typing import Optional, Dict, Any, List
from ..core.config import settings
from ..core.exceptions import LLMException
from .cache import LLMCacheManager, HybridCache
import logging
import threading

logger = logging.getLogger(__name__)


class LLMProvider:
    """
    优化的LLM Provider
    支持缓存、多模型路由和批量操作
    """
    
    _instance = None
    _initialized = False
    _lock = threading.Lock()
    
    def __new__(cls):
        """单例模式，确保全局只有一个实例"""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化LLM Provider"""
        if self._initialized:
            return
        
        self.model = settings.llm_model
        self.vision_model = settings.llm_vision_model
        self.api_key = settings.llm_api_key
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature
        self.enable_thinking = settings.llm_enable_thinking
        self._client = None
        self.cache_manager = None
        
        self._init_client()
        self._init_cache()
        
        self._initialized = True
        logger.info(f"LLM Provider初始化完成: text_model={self.model}, vision_model={self.vision_model}")
    
    def _init_client(self):
        """初始化ZhipuAI客户端 using zai-sdk"""
        try:
            from zai import ZhipuAiClient
            self._client = ZhipuAiClient(api_key=self.api_key)
            logger.info("ZhipuAI客户端初始化成功")
        except ImportError:
            raise LLMException("zai-sdk not installed. Run: pip install zai-sdk")
        except Exception as e:
            logger.error(f"ZhipuAI客户端初始化失败: {e}")
            raise
    
    def _init_cache(self):
        """初始化缓存管理器"""
        try:
            redis_host = getattr(settings, 'redis_host', None)
            redis_port = getattr(settings, 'redis_port', 6379)
            redis_password = getattr(settings, 'redis_password', None)
            
            cache = HybridCache(
                l1_size=1000,
                l1_ttl=1800,
                redis_host=redis_host,
                redis_port=redis_port,
                redis_password=redis_password,
                l2_ttl=3600
            )
            
            self.cache_manager = LLMCacheManager(cache)
            logger.info("LLM缓存管理器初始化成功")
            
        except Exception as e:
            logger.warning(f"缓存初始化失败，将禁用缓存: {e}")
            self.cache_manager = None
    
    def _is_vision_task(self, messages: List[Dict]) -> bool:
        """检测是否需要视觉模型"""
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") in ["image_url", "image"]:
                        return True
            elif isinstance(content, str):
                if any(keyword in content.lower() for keyword in ["图片", "图像", "image"]):
                    return True
        return False
    
    def _build_request_params(
        self,
        messages: List[Dict],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """构建请求参数"""
        params = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens or self.max_tokens,
            "temperature": temperature if temperature is not None else self.temperature,
        }
        
        if enable_thinking is None:
            enable_thinking = self.enable_thinking
        
        if enable_thinking:
            params["thinking"] = {"type": "enabled"}
        
        params.update(kwargs)
        return params
    
    def generate(self, prompt: str, use_cache: bool = True, 
                ttl: Optional[int] = None, use_vision: Optional[bool] = None,
                messages: Optional[List[Dict]] = None,
                max_tokens: Optional[int] = None,
                temperature: Optional[float] = None,
                enable_thinking: Optional[bool] = None,
                **kwargs) -> str:
        """
        生成文本（支持缓存和多模型路由）
        
        Args:
            prompt: 提示文本
            use_cache: 是否使用缓存
            ttl: 缓存TTL（秒）
            use_vision: 强制使用视觉模型
            messages: 消息列表
            max_tokens: 最大生成tokens
            temperature: 采样温度
            enable_thinking: 启用思考模式
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        if use_vision is None:
            use_vision = self._is_vision_task(messages)
        
        model = self.vision_model if use_vision else self.model
        
        if use_cache and self.cache_manager and not use_vision:
            cached = self.cache_manager.get_cached_response(prompt, model, **kwargs)
            if cached:
                logger.debug("使用缓存响应")
                return cached
        
        try:
            params = self._build_request_params(
                messages=messages,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                enable_thinking=enable_thinking,
                **kwargs
            )
            
            logger.info(f"路由到模型: {model} (vision_task={use_vision})")
            
            response = self._client.chat.completions.create(**params)
            result = response.choices[0].message.content
            
            if use_cache and self.cache_manager and not use_vision:
                self.cache_manager.cache_response(
                    prompt, model, result, ttl, **kwargs
                )
            
            return result
            
        except Exception as e:
            raise LLMException(f"Error generating text: {str(e)}")
    
    def generate_with_vision(
        self,
        prompt: str,
        image_url: Optional[str] = None,
        image_base64: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        使用视觉模型生成文本
        
        Args:
            prompt: 文本提示
            image_url: 图片URL
            image_base64: Base64编码的图片数据
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        content = [{"type": "text", "text": prompt}]
        
        if image_url:
            content.append({
                "type": "image_url",
                "image_url": {"url": image_url}
            })
        elif image_base64:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}
            })
        
        messages = [{"role": "user", "content": content}]
        
        return self.generate(messages=messages, use_vision=True, use_cache=False, **kwargs)
    
    def generate_stream(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ):
        """
        流式生成文本
        
        Args:
            prompt: 文本提示
            messages: 消息列表
            use_vision: 强制使用视觉模型
            enable_thinking: 启用思考模式
            **kwargs: 其他参数
            
        Yields:
            文本块
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        if use_vision is None:
            use_vision = self._is_vision_task(messages)
        
        model = self.vision_model if use_vision else self.model
        
        params = self._build_request_params(
            messages=messages,
            model=model,
            enable_thinking=enable_thinking,
            **kwargs
        )
        params["stream"] = True
        
        try:
            response = self._client.chat.completions.create(**params)
            
            for chunk in response:
                delta = chunk.choices[0].delta
                if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                    yield delta.reasoning_content
                if delta.content:
                    yield delta.content
                    
        except Exception as e:
            raise LLMException(f"Error in streaming generation: {str(e)}")
    
    def embed(self, text: str, use_cache: bool = True, 
             ttl: Optional[int] = None) -> List[float]:
        """
        生成embedding（支持缓存）
        
        Args:
            text: 文本内容
            use_cache: 是否使用缓存
            ttl: 缓存TTL（秒）
            
        Returns:
            embedding向量
        """
        if use_cache and self.cache_manager:
            cached = self.cache_manager.get_cached_embedding(text)
            if cached:
                logger.debug("使用缓存embedding")
                return cached
        
        try:
            response = self._client.embeddings.create(
                model="embedding-3",
                input=text
            )
            embedding = response.data[0].embedding
            
            if use_cache and self.cache_manager:
                self.cache_manager.cache_embedding(text, embedding, ttl=ttl)
            
            return embedding
            
        except Exception as e:
            raise LLMException(f"Error generating embedding: {str(e)}")
    
    def batch_embed(self, texts: List[str], use_cache: bool = True) -> List[List[float]]:
        """
        批量生成embedding（优化版本）
        
        Args:
            texts: 文本列表
            use_cache: 是否使用缓存
            
        Returns:
            embedding向量列表
        """
        embeddings = []
        uncached_texts = []
        uncached_indices = []
        
        if use_cache and self.cache_manager:
            for i, text in enumerate(texts):
                cached = self.cache_manager.get_cached_embedding(text)
                if cached:
                    embeddings.append(cached)
                else:
                    embeddings.append(None)
                    uncached_texts.append(text)
                    uncached_indices.append(i)
        else:
            uncached_texts = texts
            uncached_indices = list(range(len(texts)))
            embeddings = [None] * len(texts)
        
        if uncached_texts:
            logger.info(f"批量生成 {len(uncached_texts)} 个embedding")
            
            response = self._client.embeddings.create(
                model="embedding-3",
                input=uncached_texts
            )
            new_embeddings = [item.embedding for item in response.data]
            
            for idx, embedding in zip(uncached_indices, new_embeddings):
                embeddings[idx] = embedding
                
                if use_cache and self.cache_manager:
                    self.cache_manager.cache_embedding(
                        uncached_texts[uncached_indices.index(idx)],
                        embedding
                    )
        
        return embeddings
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        if self.cache_manager:
            return self.cache_manager.get_stats()
        return {"cache_enabled": False}
    
    def clear_cache(self) -> None:
        """清空缓存"""
        if self.cache_manager:
            self.cache_manager.clear()
            logger.info("LLM缓存已清空")


def get_llm_provider() -> LLMProvider:
    """
    获取LLM Provider单例实例
    
    Returns:
        LLMProvider实例
    """
    return LLMProvider()
