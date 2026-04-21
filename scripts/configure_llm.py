"""
LLM 配置脚本
支持本地 Ollama 和云端 API，可灵活切换
"""
import os
import sys
import json
from pathlib import Path


def check_ollama_installed():
    """检查 Ollama 是否安装"""
    import subprocess
    try:
        result = subprocess.run(['ollama', '--version'], 
                              capture_output=True, 
                              text=True, 
                              timeout=5)
        return result.returncode == 0
    except:
        return False


def check_ollama_running():
    """检查 Ollama 服务是否运行"""
    import subprocess
    try:
        result = subprocess.run(['ollama', 'list'], 
                              capture_output=True, 
                              text=True, 
                              timeout=5)
        return result.returncode == 0
    except:
        return False


def create_llm_provider_file(mode='local', api_key=None):
    """创建 LLM Provider 配置文件"""
    
    if mode == 'local':
        content = '''"""
本地 LLM Provider - 使用 Ollama
支持灵活切换到云端 LLM
"""
from openai import OpenAI
import logging

logger = logging.getLogger(__name__)


class LLMProvider:
    """本地 LLM 提供者（Ollama）"""
    
    def __init__(self, model: str = 'qwen2.5:7b'):
        """
        初始化本地 LLM
        
        Args:
            model: 模型名称（默认 qwen2.5:7b）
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
'''
    
    else:  # cloud mode
        content = f'''"""
云端 LLM Provider - 使用智谱 AI 或 OpenAI
支持灵活切换到本地 LLM
"""
from openai import OpenAI
import os
import logging

logger = logging.getLogger(__name__)


class CloudLLMProvider:
    """云端 LLM 提供者"""
    
    def __init__(self, provider: str = 'zhipu', api_key: str = '{api_key or ""}'):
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
            self.client = OpenAI(api_key=self.api_key)
            self.model = 'gpt-3.5-turbo'
        else:
            raise ValueError(f"不支持的云服务商：{provider}")
        
        self.mode = 'cloud'
        logger.info(f"云端 LLM Provider 初始化完成：{{provider}} - {{self.model}}")
    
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
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"云端 LLM 生成失败：{{e}}")
            raise
    
    def switch_to_local(self, model: str = 'qwen2.5:7b'):
        """切换到本地 LLM"""
        from openai import OpenAI
        return LocalLLMProvider(model=model)


class LocalLLMProvider:
    """本地 LLM 提供者（Ollama）"""
    
    def __init__(self, model: str = 'qwen2.5:7b'):
        self.model = model
        self.client = OpenAI(
            base_url='http://localhost:11434/v1',
            api_key='ollama'
        )
        self.mode = 'local'
    
    def generate(self, prompt: str, temperature: float = 0.0) -> str:
        """生成文本"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature
        )
        return response.choices[0].message.content


def get_llm(mode: str = 'cloud', **kwargs):
    """获取 LLM 实例"""
    if mode == 'local':
        return LocalLLMProvider(kwargs.get('model', 'qwen2.5:7b'))
    elif mode == 'cloud':
        return CloudLLMProvider(
            provider=kwargs.get('provider', 'zhipu'),
            api_key=kwargs.get('api_key')
        )
    else:
        raise ValueError(f"不支持的模式：{{mode}}")
'''
    
    # 写入文件
    llm_provider_path = Path('src/prome/core/llm_provider.py')
    llm_provider_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(llm_provider_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ LLM Provider 文件已创建：{llm_provider_path.absolute()}")
    return llm_provider_path


def create_env_template():
    """创建 .env 模板文件"""
    env_path = Path('.env')
    
    content = '''# LLM 配置
# 本地 LLM（Ollama）
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b

# 云端 LLM（可选，用于切换）
# 智谱 AI: https://open.bigmodel.cn
ZHIPUAI_API_KEY=your_zhipu_api_key_here

# OpenAI: https://platform.openai.com
OPENAI_API_KEY=sk-your_openai_api_key_here

# 其他配置
LOG_LEVEL=INFO
CHROMA_DB_PATH=data/chroma_db
'''
    
    with open(env_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ .env 模板文件已创建：{env_path.absolute()}")
    return env_path


def main():
    """主配置流程"""
    print("\n" + "="*80)
    print(" 🔧 LLM 配置向导")
    print(" 本地 Ollama 配置（保留云端切换能力）")
    print("="*80)
    
    # 1. 检查 Ollama
    print("\n1️⃣ 检查 Ollama 安装")
    
    if check_ollama_installed():
        print("   ✅ Ollama 已安装")
        
        if check_ollama_running():
            print("   ✅ Ollama 服务正在运行")
        else:
            print("   ⚠️  Ollama 服务未运行")
            print("      请启动：ollama serve")
    else:
        print("   ❌ Ollama 未安装")
        print("\n📋 安装步骤:")
        print("   1. 访问 https://ollama.ai")
        print("   2. 下载 Windows 版本")
        print("   3. 安装并启动")
        print("\n   安装完成后运行：ollama pull qwen2.5:7b")
    
    # 2. 创建配置文件
    print("\n2️⃣ 创建配置文件")
    
    create_llm_provider_file(mode='local')
    create_env_template()
    
    # 3. 创建测试脚本
    print("\n3️⃣ 创建测试脚本")
    
    test_script = '''"""
LLM 配置测试
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from prome.core.llm_provider import LLMProvider

def test_llm():
    """测试 LLM"""
    print("\\n" + "="*80)
    print(" 🧪 LLM 测试")
    print("="*80)
    
    try:
        llm = LLMProvider(model='qwen2.5:7b')
        print(f"✅ LLM 初始化成功")
        print(f"   模式：{llm.mode}")
        print(f"   模型：{llm.model}")
        
        # 测试生成
        print("\\n测试问题：你好，介绍一下你自己")
        response = llm.generate("你好，介绍一下你自己")
        print(f"✅ 回答：{response[:200]}...")
        
        # 测试切换
        print("\\n✅ 可以切换到云端:")
        print("   cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='...')")
        
        print("\\n✅ LLM 测试成功！")
        return True
        
    except Exception as e:
        print(f"\\n❌ 测试失败：{e}")
        print("\\n请确保:")
        print("   1. Ollama 已安装")
        print("   2. 模型已下载：ollama pull qwen2.5:7b")
        print("   3. Ollama 服务正在运行：ollama serve")
        return False

if __name__ == "__main__":
    test_llm()
'''
    
    test_path = Path('tests/test_llm_config.py')
    test_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(test_path, 'w', encoding='utf-8') as f:
        f.write(test_script)
    
    print(f"✅ 测试脚本已创建：{test_path.absolute()}")
    
    # 4. 总结
    print("\n" + "="*80)
    print(" 📋 配置总结")
    print("="*80)
    
    print("""
✅ 已完成配置:
   1. LLM Provider 文件：src/prome/core/llm_provider.py
   2. 环境变量模板：.env
   3. 测试脚本：tests/test_llm_config.py

📋 下一步:
   1. 安装 Ollama: https://ollama.ai
   2. 下载模型：ollama pull qwen2.5:7b
   3. 启动服务：ollama serve
   4. 运行测试：python tests/test_llm_config.py

🔄 切换到云端:
   在代码中使用:
   cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='your_key')
    """)
    
    print("="*80)


if __name__ == "__main__":
    main()
