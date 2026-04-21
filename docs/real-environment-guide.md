# 🚀 真实环境运行指南

## 📋 目录

1. [为什么使用模拟环境](#为什么使用模拟环境)
2. [真实环境配置](#真实环境配置)
3. [真实环境运行步骤](#真实环境运行步骤)
4. [完整示例代码](#完整示例代码)
5. [常见问题解决](#常见问题解决)

---

## 🤔 为什么使用模拟环境？

### 优势

| 特性 | 模拟环境 | 真实环境 |
|------|---------|---------|
| **运行速度** | 毫秒级 | 秒级（网络延迟） |
| **成本** | 零成本 | 需要 API Key |
| **安全性** | 完全安全 | 可能误操作 |
| **可重复性** | 100% 一致 | 结果可能波动 |
| **调试难度** | 容易 | 较难 |

### 使用场景

**模拟环境适合**:
- ✅ 代码逻辑验证
- ✅ 功能演示
- ✅ 单元测试
- ✅ 架构展示

**真实环境适合**:
- ✅ 实际学习任务
- ✅ 生产环境部署
- ✅ 性能测试
- ✅ 真实知识获取

---

## 🔧 真实环境配置

### 1. 环境准备

#### Python 环境
```bash
# 确认 Python 版本 >= 3.9
python --version

# 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

#### 安装依赖
```bash
# 安装所有依赖
pip install -r requirements.txt

# 确认关键库已安装
pip install chromadb pyautogui networkx pyyaml
```

### 2. 配置 LLM（必需）

#### 方案 1: 使用本地 LLM（免费）

**安装 Ollama**:
```bash
# Windows 下载安装
# https://ollama.ai/download

# 安装后运行
ollama pull qwen2.5:7b  # 或 llama3.2
```

**配置代码**:
```python
# src/prome/core/llm_provider.py
from openai import OpenAI

class LLMProvider:
    def __init__(self):
        # 使用本地 Ollama
        self.client = OpenAI(
            base_url='http://localhost:11434/v1',
            api_key='ollama'  # 本地不需要 key
        )
        self.model = 'qwen2.5:7b'
    
    def generate(self, prompt: str, temperature: float = 0.0) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature
        )
        return response.choices[0].message.content
```

#### 方案 2: 使用云端 LLM（付费，质量更好）

**配置 OpenAI**:
```python
import os

# 设置环境变量
os.environ['OPENAI_API_KEY'] = 'sk-...'  # 你的 API Key

# 代码中使用
from openai import OpenAI

class LLMProvider:
    def __init__(self):
        self.client = OpenAI()
        self.model = 'gpt-3.5-turbo'  # 或 gpt-4
```

**配置智谱 AI（国内推荐）**:
```python
# 设置环境变量
os.environ['ZHIPUAI_API_KEY'] = '...'  # 申请地址：https://open.bigmodel.cn

from zhipuai import ZhipuAI

class LLMProvider:
    def __init__(self):
        self.client = ZhipuAI(api_key=os.environ['ZHIPUAI_API_KEY'])
        self.model = 'glm-4-flash'
```

### 3. 配置 Perception（可选，用于 OCR）

#### 方案 1: 使用 PaddleOCR（推荐）

```bash
pip install paddlepaddle paddleocr
```

```python
# src/prome/perception/ocr.py
from paddleocr import PaddleOCR

class OCRProvider:
    def __init__(self):
        self.ocr = PaddleOCR(use_angle_cls=True, lang='ch')
    
    def recognize(self, image_path: str) -> list:
        result = self.ocr.ocr(image_path, cls=True)
        texts = []
        for line in result[0]:
            texts.append({
                'text': line[1][0],
                'position': line[0],  # 四个角的坐标
                'confidence': line[1][1]
            })
        return texts
```

#### 方案 2: 使用 pytesseract

```bash
pip install pytesseract pillow
# 安装 Tesseract-OCR: https://github.com/tesseract-ocr/tesseract
```

### 4. 配置文件

创建 `.env` 文件在项目根目录:
```bash
# LLM 配置
OPENAI_API_KEY=sk-...
ZHIPUAI_API_KEY=...
OLLAMA_BASE_URL=http://localhost:11434

# 数据库配置
CHROMA_DB_PATH=data/chroma_db

# 其他配置
LOG_LEVEL=INFO
```

加载环境变量:
```python
# src/prome/core/config.py
import os
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件

class Settings:
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.zhipuai_api_key = os.getenv('ZHIPUAI_API_KEY')
        self.ollama_base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.chroma_db_path = os.getenv('CHROMA_DB_PATH', 'data/chroma_db')

settings = Settings()
```

---

## 🎯 真实环境运行步骤

### 步骤 1: 创建真实环境的学习任务

```python
# tests/real_sts2_learning.py
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.prome.browser.learning import WebLearningTask
from src.prome.core.llm_provider import LLMProvider
from src.prome.memory.chroma_vector_db import ChromaVectorDB
from src.prome.perception.ocr_provider import OCRProvider
from src.prome.world_state.graph_manager import GraphManager
from src.prome.memory.manager import MemoryManager
from src.prome.skills.skill_writer import SkillWriter


async def real_learning():
    """真实环境学习"""
    print("\n" + "="*80)
    print("🎮 真实环境 - 杀戮尖塔 2 攻略学习")
    print("="*80)
    
    # 1. 初始化真实组件
    print("\n1️⃣ 初始化真实组件")
    
    llm = LLMProvider()  # 真实的 LLM
    ocr = OCRProvider()  # 真实的 OCR
    
    db = ChromaVectorDB(persist_directory="data/chroma_db")
    graph_manager = GraphManager(graph_path="data/knowledge_graph.json")
    memory_manager = MemoryManager(vector_db=db)
    skill_writer = SkillWriter(output_dir="src/prome/skills/generated")
    
    print("   ✅ LLM 初始化完成")
    print(f"      模型：{llm.model}")
    
    print("   ✅ 数据库初始化完成")
    print(f"      路径：data/chroma_db")
    
    # 2. 创建学习任务
    print("\n2️⃣ 创建学习任务")
    
    task = WebLearningTask(
        actor=None,  # 使用真实的 pyautogui
        perception=ocr,
        graph_manager=graph_manager,
        memory_manager=memory_manager,
        llm_provider=llm,
        skill_writer=skill_writer,
        config={
            'max_pages': 3,
            'scroll_times': 3,
            'extraction_timeout': 30,
            'max_retries': 3
        }
    )
    
    print("   ✅ 学习任务创建完成")
    
    # 3. 执行学习
    print("\n3️⃣ 开始执行学习任务")
    print("   ⚠️  即将打开浏览器，请确保桌面环境安全")
    
    result = await task.run(
        game_name="杀戮尖塔 2",
        start_url=None,  # None 表示使用搜索引擎
        max_pages=3
    )
    
    # 4. 显示结果
    print("\n4️⃣ 学习结果")
    print(f"   ✅ 成功：{result.success}")
    print(f"   📊 访问页面数：{result.pages_visited}")
    print(f"   📚 发现教程数：{result.tutorials_found}")
    print(f"   💻 生成技能数：{result.skills_generated}")
    print(f"   ✅ 注册技能数：{result.skills_registered}")
    
    if result.errors:
        print(f"   ❌ 错误：{result.errors}")
    
    return result


if __name__ == "__main__":
    try:
        result = asyncio.run(real_learning())
        print("\n✅ 真实环境学习完成！")
    except Exception as e:
        print(f"\n❌ 学习失败：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
```

### 步骤 2: 安全测试（重要！）

在真实运行前，先进行安全测试：

```python
# tests/safety_test.py
import pyautogui
import time

print("🔒 安全测试 - 验证 pyautogui 控制")
print("\n⚠️  即将测试键鼠控制，请确保:")
print("   1. 没有重要窗口打开")
print("   2. 鼠标可以安全移动")
print("   3. 按下 Ctrl+C 可以立即停止")

input("\n按回车继续...")

# 测试鼠标移动
print("\n1️⃣ 测试鼠标移动")
pyautogui.moveTo(100, 100, duration=1)
time.sleep(0.5)
pyautogui.moveTo(200, 200, duration=1)
print("   ✅ 鼠标移动正常")

# 测试键盘输入
print("\n2️⃣ 测试键盘输入")
pyautogui.write("安全测试", interval=0.1)
print("   ✅ 键盘输入正常")

# 测试截图
print("\n3️⃣ 测试截图")
screenshot = pyautogui.screenshot()
screenshot.save("test_screenshot.png")
print("   ✅ 截图功能正常")

print("\n✅ 所有安全测试通过！")
```

### 步骤 3: 运行真实学习

```bash
# 1. 激活虚拟环境
venv\Scripts\activate

# 2. 运行安全测试
python tests/safety_test.py

# 3. 运行真实学习
python tests/real_sts2_learning.py
```

---

## 📝 完整示例代码

### 示例 1: 简单的真实网页学习

```python
# tests/simple_real_learning.py
"""
简化版真实环境学习
只使用 LLM，不使用 OCR（适合测试）
"""
import asyncio
import sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.prome.browser.learning import TutorialParser, SkillGenerator
from src.prome.core.llm_provider import LLMProvider
from src.prome.memory.chroma_vector_db import ChromaVectorDB


async def simple_learning():
    """简单学习 - 仅使用 LLM"""
    print("\n" + "="*80)
    print("📖 简单真实学习 - 仅 LLM")
    print("="*80)
    
    # 1. 初始化组件
    llm = LLMProvider()
    db = ChromaVectorDB(persist_directory="data/chroma_db")
    parser = TutorialParser(llm)
    generator = SkillGenerator(llm, None)
    
    # 2. 获取网页内容（使用 requests 而非浏览器）
    print("\n1️⃣ 获取网页内容")
    url = "https://example.com/sts2-guide"  # 替换为真实 URL
    
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        content = soup.get_text()[:5000]  # 限制长度
        print(f"   ✅ 获取成功，{len(content)} 字符")
    except Exception as e:
        print(f"   ❌ 获取失败：{e}")
        # 使用示例内容
        content = "杀戮尖塔 2 是一款 Roguelike 卡牌游戏..." * 10
    
    # 3. 解析教程
    print("\n2️⃣ 解析教程")
    tutorial = parser.parse(content, "杀戮尖塔 2")
    
    if tutorial:
        print(f"   ✅ 解析成功")
        print(f"      标题：{tutorial.title}")
        print(f"      步骤数：{len(tutorial.steps)}")
    else:
        print("   ⚠️  解析失败，使用示例数据")
    
    # 4. 存储知识
    print("\n3️⃣ 存储知识")
    knowledge = {
        "key_concepts": [
            {"name": "生命值", "definition": "角色的血量", "importance": 1.0},
            {"name": "能量", "definition": "每回合资源", "importance": 0.95}
        ],
        "facts": ["杀戮尖塔 2 是卡牌游戏"],
        "relations": []
    }
    
    ids = await db.store_knowledge(
        knowledge=knowledge,
        source_url=url,
        domain="game"
    )
    print(f"   ✅ 存储 {len(ids)} 条知识")
    
    # 5. 生成技能
    print("\n4️⃣ 生成技能")
    if tutorial and tutorial.steps:
        for step in tutorial.steps[:2]:  # 只生成前 2 个
            skill_name, code = generator.generate_skill_code("杀戮尖塔 2", step)
            print(f"   ✅ {skill_name}: {len(code)} 字符")
    
    print("\n✅ 简单学习完成！")


if __name__ == "__main__":
    asyncio.run(simple_learning())
```

### 示例 2: 使用本地 LLM

```python
# tests/local_llm_test.py
"""
测试本地 LLM（Ollama）
"""
from openai import OpenAI

def test_local_llm():
    """测试本地 LLM"""
    print("\n" + "="*80)
    print("🤖 本地 LLM 测试")
    print("="*80)
    
    # 连接本地 Ollama
    client = OpenAI(
        base_url='http://localhost:11434/v1',
        api_key='ollama'
    )
    
    # 测试问题
    prompt = """
    请简单介绍杀戮尖塔 2 这款游戏，包括:
    1. 游戏类型
    2. 核心玩法
    3. 可选角色
    
    请用 JSON 格式返回。
    """
    
    print(f"\n问题：{prompt}")
    print("\n等待 LLM 回答...\n")
    
    try:
        response = client.chat.completions.create(
            model='qwen2.5:7b',
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        
        answer = response.choices[0].message.content
        print("✅ 回答:")
        print(answer)
        
    except Exception as e:
        print(f"❌ 错误：{e}")
        print("\n请确保:")
        print("   1. Ollama 已安装")
        print("   2. 模型已下载：ollama pull qwen2.5:7b")
        print("   3. Ollama 服务正在运行")


if __name__ == "__main__":
    test_local_llm()
```

---

## 🔍 常见问题解决

### Q1: LLM 连接失败

**症状**: `ConnectionError: http://localhost:11434`

**解决方案**:
```bash
# 1. 检查 Ollama 是否运行
ollama list

# 2. 启动 Ollama
ollama serve

# 3. 下载模型
ollama pull qwen2.5:7b
```

### Q2: pyautogui 不工作

**症状**: 鼠标不移动或键盘无输入

**解决方案**:
```python
# Windows 需要管理员权限
# 右键点击终端 -> 以管理员身份运行

# 检查 pyautogui 设置
import pyautogui
pyautogui.FAILSAFE = True  # 鼠标移到屏幕角落会停止
pyautogui.PAUSE = 0.1  # 每次操作间隔
```

### Q3: ChromaDB 初始化失败

**症状**: `Error initializing ChromaDB`

**解决方案**:
```bash
# 删除旧数据库
rm -rf data/chroma_db

# 重新创建
mkdir -p data/chroma_db

# 检查权限
chmod -R 755 data/chroma_db
```

### Q4: 中文乱码

**症状**: 输出中文乱码

**解决方案**:
```python
# 设置环境变量
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 或使用 chcp（Windows）
# 在终端运行：chcp 65001
```

### Q5: 内存不足

**症状**: `MemoryError` 或系统卡顿

**解决方案**:
```python
# 1. 减少批次大小
config = {
    'max_pages': 1,  # 减少页面数
    'l0_l1_batch_size': 5  # 减少批次
}

# 2. 使用更小的模型
# Ollama: qwen2.5:1.5b 或 llama3.2:1b

# 3. 关闭其他程序
```

---

## 📊 真实环境 vs 模拟环境对比

| 特性 | 模拟环境 | 真实环境 |
|------|---------|---------|
| **配置难度** | ⭐ 简单 | ⭐⭐⭐⭐ 复杂 |
| **运行速度** | ⭐⭐⭐⭐⭐ 极快 | ⭐⭐ 较慢 |
| **结果准确性** | ⭐⭐ 固定 | ⭐⭐⭐⭐⭐ 真实 |
| **成本** | ⭐⭐⭐⭐⭐ 免费 | ⭐⭐ 需要 API |
| **安全性** | ⭐⭐⭐⭐⭐ 安全 | ⭐⭐⭐ 需注意 |
| **适用场景** | 演示/测试 | 生产/实验 |

---

## ✅ 推荐流程

### 初学者
```
1. 运行模拟演示 (tests/demo_web_learning.py)
   ↓ 理解架构
2. 运行简单真实学习 (tests/simple_real_learning.py)
   ↓ 配置 LLM
3. 运行完整真实学习 (tests/real_sts2_learning.py)
   ↓ 配置 OCR
4. 自定义学习任务
```

### 有经验用户
```
1. 配置 LLM (本地或云端)
2. 配置 OCR (可选)
3. 运行真实学习
4. 优化和调优
```

---

## 🎯 下一步

1. **选择 LLM 方案**:
   - 本地：Ollama（免费，需要 GPU）
   - 云端：智谱/OpenAI（付费，质量好）

2. **配置环境**:
   ```bash
   pip install -r requirements.txt
   # 编辑 .env 文件
   ```

3. **运行测试**:
   ```bash
   python tests/local_llm_test.py  # 测试 LLM
   python tests/safety_test.py     # 测试安全
   python tests/real_sts2_learning.py  # 真实学习
   ```

4. **开始真实学习**!

---

**文档版本**: v1.0.0  
**更新时间**: 2026-04-15
