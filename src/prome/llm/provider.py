from typing import Optional, Dict, Any, List, Union, Tuple
from ..core.config import settings
from ..core.exceptions import LLMException
import logging
import asyncio
import numpy as np

logger = logging.getLogger(__name__)


class LLMProvider:
    """LLM provider for interacting with various language models with multi-model routing"""
    
    def __init__(self):
        self.model = settings.volcengine_model  # 默认使用火山引擎 DeepSeek V3
        self.vision_model = settings.volcengine_model  # 火山引擎暂不支持视觉，使用同一模型
        self.thinking_model = settings.volcengine_model  # 火山引擎暂不支持思考模式，使用同一模型
        self.code_model = settings.volcengine_model  # 火山引擎暂不支持代码专用，使用同一模型
        self.api_key = settings.volcengine_api_key  # 火山引擎 API Key
        self.base_url = settings.volcengine_base_url  # 火山引擎 API 地址
        self.zhipuai_api_key = settings.zhipuai_api_key  # 智谱AI API Key
        self.zhipuai_vision_model = settings.zhipuai_vision_model  # GLM-4V-Flash 视觉模型
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature
        self.enable_thinking = settings.llm_enable_thinking
        self._client = None
        self._vision_client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize LLM clients (VolcEngine + GLM-4V)"""
        try:
            # 使用火山引擎 DeepSeek V3 API
            import requests
            
            # 验证 API Key
            if not self.api_key or self.api_key.startswith("ark-"):
                logger.info(f"Initializing VolcEngine DeepSeek V3 client")
                logger.info(f"Base URL: {self.base_url}")
                logger.info(f"Model: {self.model}")
                self._client = requests  # 使用 requests 作为客户端
                logger.info(f"VolcEngine client initialized: model={self.model}")
            else:
                raise LLMException("Invalid VolcEngine API key format")
                
        except Exception as e:
            raise LLMException(f"Failed to initialize VolcEngine client: {str(e)}")
        
        # 初始化 GLM-4V-Flash 视觉客户端
        if self.zhipuai_api_key:
            try:
                from zhipuai import ZhipuAI
                self._vision_client = ZhipuAI(api_key=self.zhipuai_api_key)
                logger.info(f"GLM-4V-Flash vision client initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize GLM-4V client: {e}")
                self._vision_client = None
    
    def _is_vision_task(self, messages: List[Dict]) -> bool:
        """Detect if the task requires vision model"""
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
    
    def _select_model(self, messages: List[Dict], use_vision: Optional[bool] = None, 
                      task_type: Optional[str] = None) -> str:
        """Select appropriate model based on task type"""
        if use_vision is None:
            use_vision = self._is_vision_task(messages)
        
        if use_vision:
            return self.vision_model
        
        if task_type == "thinking":
            return self.thinking_model
        elif task_type == "code":
            return self.code_model
        
        return self.model
    
    def _build_request_params(
        self,
        messages: List[Dict],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Build request parameters"""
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
    
    def generate(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> str:
        """
        Generate text using VolcEngine DeepSeek V3 API
        
        Args:
            prompt: Text prompt (used if messages is None)
            messages: Chat messages list
            use_vision: Not used for VolcEngine
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            enable_thinking: Not used for VolcEngine
            **kwargs: Additional parameters
            
        Returns:
            Generated text content
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        model = self.model
        
        logger.info(f"Using VolcEngine DeepSeek V3: {model}")
        
        try:
            # 使用火山引擎 API
            return self._generate_with_volcengine(
                messages=messages,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
        except Exception as e:
            logger.error(f"VolcEngine generation error: {str(e)}")
            raise LLMException(f"Error generating text: {str(e)}")
    
    def _generate_with_volcengine(
        self,
        messages: List[Dict],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False,
        **kwargs
    ) -> str:
        """使用火山引擎 DeepSeek V3 API 生成文本"""
        import requests
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        else:
            payload["max_tokens"] = self.max_tokens
            
        if temperature is not None:
            payload["temperature"] = temperature
        else:
            payload["temperature"] = self.temperature
        
        # 添加其他参数
        payload.update(kwargs)
        
        # 设置请求头
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 发送请求
        timeout = kwargs.get('timeout', 120)  # 默认 2 分钟超时
        response = requests.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
            timeout=timeout
        )
        
        if response.status_code != 200:
            raise LLMException(f"VolcEngine API error ({response.status_code}): {response.text}")
        
        result = response.json()
        
        # 提取响应内容
        if "choices" in result and len(result["choices"]) > 0:
            return result["choices"][0]["message"]["content"]
        else:
            raise LLMException("Invalid response format from VolcEngine API")
    
    async def understand_image(self, image: np.ndarray, prompt: str) -> str:
        """Use GLM-4V-Flash to understand an image and return text description.
        
        Args:
            image: numpy array (screenshot)
            prompt: question about the image
            
        Returns:
            Text description from the vision model
        """
        if self._vision_client is None:
            logger.warning("GLM-4V vision client not available, returning empty description")
            return "(Visual understanding unavailable)"
        
        try:
            import base64
            import cv2
            
            # Encode image to base64
            _, buffer = cv2.imencode('.png', image)
            img_base64 = base64.b64encode(buffer).decode('utf-8')
            
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{img_base64}"}
                        },
                        {"type": "text", "text": prompt}
                    ]
                }
            ]
            
            response = self._vision_client.chat.completions.create(
                model=self.zhipuai_vision_model,
                messages=messages,
                max_tokens=500,
                temperature=0.1
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.warning(f"GLM-4V visual understanding failed: {e}")
            return f"(Visual understanding failed: {e})"
    
    async def async_generate(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> str:
        """
        Async version of generate using asyncio.to_thread
        
        Args:
            prompt: Text prompt (used if messages is None)
            messages: Chat messages list (can include image content)
            use_vision: Force use vision model (None for auto-detect)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            enable_thinking: Enable thinking mode for supported models
            **kwargs: Additional parameters
            
        Returns:
            Generated text content
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate(
                prompt=prompt,
                messages=messages,
                use_vision=use_vision,
                max_tokens=max_tokens,
                temperature=temperature,
                enable_thinking=enable_thinking,
                **kwargs
            )
        )
    
    def generate_with_vision(
        self,
        prompt: str,
        image_url: Optional[str] = None,
        image_base64: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text with image input using vision model
        
        Args:
            prompt: Text prompt
            image_url: Image URL
            image_base64: Base64 encoded image data
            **kwargs: Additional parameters
            
        Returns:
            Generated text content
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
        
        return self.generate(messages=messages, use_vision=True, **kwargs)
    
    def generate_stream(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ):
        """
        Generate text with streaming output
        
        Args:
            prompt: Text prompt
            messages: Chat messages list
            use_vision: Force use vision model
            enable_thinking: Enable thinking mode
            **kwargs: Additional parameters
            
        Yields:
            Text chunks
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
            logger.error(f"LLM streaming error: {str(e)}")
            raise LLMException(f"Error in streaming generation: {str(e)}")
    
    def embed(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            # 检查是否使用 Ollama
            if self._client is None:
                # 使用 Ollama API 生成 embedding
                return self._embed_with_ollama(text)
            else:
                # 使用 ZhipuAI
                response = self._client.embeddings.create(
                    model="embedding-3",
                    input=text
                )
                return response.data[0].embedding
        except Exception as e:
            raise LLMException(f"Error generating embedding: {str(e)}")
    
    def _embed_with_ollama(self, text: str) -> List[float]:
        """使用 Ollama API 生成 embedding"""
        import requests
        
        try:
            response = requests.post(
                f"{settings.ollama_base_url}/api/embeddings",
                json={
                    "model": "nomic-embed-text",  # 使用 Ollama 的 embedding 模型
                    "prompt": text
                },
                timeout=30
            )
            
            if response.status_code != 200:
                raise LLMException(f"Ollama embedding error: {response.status_code} - {response.text}")
            
            result = response.json()
            return result["embedding"]
            
        except requests.exceptions.ConnectionError:
            raise LLMException("Ollama service not running for embedding")
        except Exception as e:
            raise LLMException(f"Ollama embedding error: {str(e)}")
    
    def batch_embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        try:
            response = self._client.embeddings.create(
                model="embedding-3",
                input=texts
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            raise LLMException(f"Error generating batch embeddings: {str(e)}")
    
    def generate_thinking(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        **kwargs
    ) -> str:
        """
        Generate text using thinking model for deep analysis
        
        Args:
            prompt: Text prompt
            messages: Chat messages list
            **kwargs: Additional parameters
            
        Returns:
            Generated text content
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        model = self.thinking_model
        logger.info(f"Using thinking model: {model}")
        
        try:
            params = self._build_request_params(
                messages=messages,
                model=model,
                enable_thinking=True,
                **kwargs
            )
            
            response = self._client.chat.completions.create(**params)
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Thinking model error: {str(e)}")
            raise LLMException(f"Error in thinking generation: {str(e)}")
    
    async def async_generate_thinking(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        **kwargs
    ) -> str:
        """Async version of generate_thinking"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate_thinking(prompt=prompt, messages=messages, **kwargs)
        )
    
    def generate_code(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        **kwargs
    ) -> str:
        """
        Generate code using code model
        
        Args:
            prompt: Text prompt
            messages: Chat messages list
            **kwargs: Additional parameters
            
        Returns:
            Generated code content
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        model = self.code_model
        logger.info(f"Using code model: {model}")
        
        try:
            params = self._build_request_params(
                messages=messages,
                model=model,
                temperature=0.0,  # 代码生成使用低温度
                **kwargs
            )
            
            response = self._client.chat.completions.create(**params)
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Code model error: {str(e)}")
            raise LLMException(f"Error in code generation: {str(e)}")
    
    async def async_generate_code(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        **kwargs
    ) -> str:
        """Async version of generate_code"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate_code(prompt=prompt, messages=messages, **kwargs)
        )
    
    def generate_with_usage(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> Tuple[str, Any]:
        """
        生成文本并返回Token使用信息
        
        Returns:
            (生成的文本内容, TokenUsage对象)
        """
        from prome.core.token_counter import extract_usage_from_response, estimate_cost, TokenUsage
        
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        if use_vision is None:
            use_vision = self._is_vision_task(messages)
        
        model = self.vision_model if use_vision else self.model
        
        try:
            params = self._build_request_params(
                messages=messages,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                enable_thinking=enable_thinking,
                **kwargs
            )
            
            response = self._client.chat.completions.create(**params)
            
            content = response.choices[0].message.content
            
            usage = extract_usage_from_response(response)
            if usage is None:
                usage = TokenUsage(model=model)
            
            usage.cost = estimate_cost(usage)
            
            return content, usage
            
        except Exception as e:
            logger.error(f"LLM generation error: {str(e)}")
            raise LLMException(f"Error generating text: {str(e)}")
    
    async def async_generate_with_usage(
        self,
        prompt: str,
        messages: Optional[List[Dict]] = None,
        use_vision: Optional[bool] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        enable_thinking: Optional[bool] = None,
        **kwargs
    ) -> Tuple[str, Any]:
        """异步生成文本并返回Token使用信息"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate_with_usage(
                prompt=prompt,
                messages=messages,
                use_vision=use_vision,
                max_tokens=max_tokens,
                temperature=temperature,
                enable_thinking=enable_thinking,
                **kwargs
            )
        )
    
    async def chat(self, prompt: str, temperature: Optional[float] = None, max_tokens: Optional[int] = None, **kwargs) -> str:
        """
        蒸馏系统兼容接口
        
        蒸馏系统期望 llm.chat(prompt, temperature=xxx) 接口，
        此方法作为 alias 转发到 async_generate。
        
        Args:
            prompt: 提示文本
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 额外参数
        
        Returns:
            生成的文本
        """
        return await self.async_generate(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )


def get_llm_provider() -> LLMProvider:
    """Get LLM Provider instance"""
    return LLMProvider()
