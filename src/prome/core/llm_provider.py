"""
本地 LLM Provider - 使用 Ollama
支持灵活切换到云端 LLM
"""
from openai import OpenAI
import logging
import asyncio

logger = logging.getLogger(__name__)


class LLMProvider:
    """本地 LLM 提供者（Ollama）"""
    
    def __init__(self, model: str = 'qwen3.5:4b'):
        """
        初始化本地 LLM
        
        Args:
            model: 模型名称（默认 qwen3.5:4b）
        """
        self.model = model
        self.client = OpenAI(
            base_url='http://localhost:11434/v1',
            api_key='ollama'  # Ollama 不需要真实 API Key
        )
        self.mode = 'local'
        logger.info(f"LLM Provider 初始化完成（本地模式）: {model}")
    
    def generate(self, prompt: str, temperature: float = 0.0) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            temperature: 温度（0.0 为确定性输出）
            
        Returns:
            生成的文本
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                timeout=120  # 2 分钟超时
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM 生成失败：{e}")
            raise
    
    async def async_generate(self, prompt: str, temperature: float = 0.0) -> str:
        """
        异步版本生成文本
        
        Args:
            prompt: 输入提示
            temperature: 温度（0.0 为确定性输出）
            
        Returns:
            生成的文本
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate(prompt=prompt, temperature=temperature)
        )
    
    def switch_to_cloud(self, provider: str = 'zhipu', api_key: str = None):
        """
        切换到云端 LLM
        
        Args:
            provider: 云服务商（zhipu/openai）
            api_key: API Key
            
        Returns:
            新的 CloudLLMProvider 实例
        """
        if provider == 'zhipu':
            return CloudLLMProvider(provider='zhipu', api_key=api_key)
        elif provider == 'openai':
            return CloudLLMProvider(provider='openai', api_key=api_key)
        else:
            raise ValueError(f"不支持的云服务商：{provider}")


class CloudLLMProvider:
    """云端 LLM 提供者"""
    
    def __init__(self, provider: str = 'zhipu', api_key: str = None):
        """
        初始化云端 LLM
        
        Args:
            provider: 云服务商（zhipu/openai）
            api_key: API Key
        """
        self.provider = provider
        self.api_key = api_key or self._get_api_key(provider)
        
        if provider == 'zhipu':
            from zhipuai import ZhipuAI
            self.client = ZhipuAI(api_key=self.api_key)
            self.model = 'glm-4-flash'
        elif provider == 'openai':
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key)
            self.model = 'gpt-3.5-turbo'
        else:
            raise ValueError(f"不支持的云服务商：{provider}")
        
        self.mode = 'cloud'
    
    def _get_api_key(self, provider: str) -> str:
        """从环境变量获取 API Key"""
        if provider == 'zhipu':
            key = os.getenv('ZHIPUAI_API_KEY')
            if not key:
                raise ValueError("未设置 ZHIPUAI_API_KEY 环境变量")
            return key
        elif provider == 'openai':
            key = os.getenv('OPENAI_API_KEY')
            if not key:
                raise ValueError("未设置 OPENAI_API_KEY 环境变量")
            return key
        else:
            raise ValueError(f"不支持的云服务商：{provider}")
    
    def generate(self, prompt: str, temperature: float = 0.0) -> str:
        """生成文本"""
        try:
            if self.provider == 'zhipu':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature
                )
                return response.choices[0].message.content
            elif self.provider == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature
                )
                return response.choices[0].message.content
        except Exception as e:
            logger.error(f"云端 LLM 生成失败：{e}")
            raise
    
    async def async_generate(self, prompt: str, temperature: float = 0.0) -> str:
        """异步版本生成文本"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate(prompt=prompt, temperature=temperature)
        )
    
    def switch_to_local(self, model: str = 'qwen2.5:7b'):
        """切换到本地 LLM"""
        return LLMProvider(model=model)


# 便捷函数
def get_llm(mode: str = 'local', **kwargs):
    """
    获取 LLM 实例
    
    Args:
        mode: 模式（local/cloud）
        **kwargs: 其他参数
        
    Returns:
        LLMProvider 实例
    """
    if mode == 'local':
        return LLMProvider(kwargs.get('model', 'qwen2.5:7b'))
    elif mode == 'cloud':
        return CloudLLMProvider(
            provider=kwargs.get('provider', 'zhipu'),
            api_key=kwargs.get('api_key')
        )
    else:
        raise ValueError(f"不支持的模式：{mode}")


# 使用示例
if __name__ == "__main__":
    # 使用本地 LLM
    llm = LLMProvider()
    response = llm.generate("你好，介绍一下你自己")
    print("本地 LLM 回答:", response)
    
    # 切换到云端
    # cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='your_api_key')
    # response = cloud_llm.generate("你好")
    # print("云端 LLM 回答:", response)
