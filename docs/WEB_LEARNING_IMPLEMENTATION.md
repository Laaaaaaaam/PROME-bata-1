# PROME 网页学习功能实现文档

## 一、功能概述

实现了使用PROME六大核心模块自主浏览网页学习游戏教程的功能。

## 二、六大模块协作流程

```
┌─────────────────────────────────────────────────────────────────┐
│                    网页学习六大模块协作                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. 感知管道 (PerceptionPipeline)                               │
│     ├─ ScreenCapture: 截取屏幕                                  │
│     ├─ YOLODetector: 检测UI元素                                 │
│     └─ PaddleOCR: 识别网页文字                                  │
│                                                                 │
│  2. 三脑架构 - Actor                                            │
│     ├─ MouseAutomation: 模拟鼠标点击                            │
│     ├─ KeyboardInput: 模拟键盘输入                              │
│     └─ 浏览器操作: 打开、导航、搜索、滚动                        │
│                                                                 │
│  3. 世界状态图 (GraphManager)                                   │
│     ├─ SQLiteStore: 存储浏览状态                                │
│     ├─ Simhash: 状态去重                                        │
│     └─ 记录页面关系和访问历史                                   │
│                                                                 │
│  4. 记忆系统 (MemoryManager)                                    │
│     ├─ ContextRAM: 短期记忆                                     │
│     ├─ VectorDB: 向量存储教程内容                               │
│     └─ GraphDB: 知识图谱                                        │
│                                                                 │
│  5. LLM (LLMProvider)                                           │
│     ├─ 理解教程内容                                             │
│     ├─ 提取操作步骤                                             │
│     └─ 生成技能代码                                             │
│                                                                 │
│  6. 四级蒸馏 (DistillationEngine)                               │
│     ├─ L0: 原始日志                                             │
│     ├─ L1: 房间知识                                             │
│     ├─ L2: 会话知识                                             │
│     └─ L3: 跨游戏原则                                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 三、实现文件

| 文件 | 说明 |
|------|------|
| `src/prome/browser/learning.py` | 网页学习核心实现 |
| `src/prome/browser/__init__.py` | 模块导出 |
| `src/prome/meta/controller.py` | 集成learn_from_web方法 |
| `scripts/test_web_learning.py` | 测试脚本 |

## 四、核心类

### 4.1 WebBrowserController

使用Actor模块的键鼠模拟能力操作浏览器：

```python
class WebBrowserController:
    async def open_browser(browser="chrome") -> bool
    async def navigate_to_url(url: str) -> bool
    async def search(query: str, engine: str = "baidu") -> bool
    async def scroll_page(direction: str, times: int) -> None
    async def click_at(x: int, y: int) -> bool
    async def go_back() -> None
```

### 4.2 ContentExtractor

使用感知管道的OCR能力提取网页内容：

```python
class ContentExtractor:
    async def extract_text() -> List[Dict[str, Any]]
    async def find_clickable_elements(keywords: List[str]) -> List[Dict[str, Any]]
    async def get_page_content() -> str
```

### 4.3 TutorialParser

使用LLM理解教程内容并提取操作步骤：

```python
class TutorialParser:
    def parse(content: str, game_name: str) -> Optional[GameTutorial]
```

### 4.4 SkillGenerator

将教程步骤转换为可执行的技能代码：

```python
class SkillGenerator:
    def generate_skill_code(game_name: str, step: TutorialStep) -> Tuple[str, str]
    def register_skill(skill_name: str, code: str, description: str) -> bool
```

### 4.5 WebLearningTask

整合六大模块实现完整的网页学习流程：

```python
class WebLearningTask:
    async def run(game_name: str, max_pages: int = 5) -> WebLearningResult
```

## 五、使用方法

### 5.1 基本使用

```python
import asyncio
from prome.meta.controller import MetaController, MetaConfig

async def main():
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=10.0,
        llm_timeout=30.0
    )
    
    ctrl = MetaController(cfg)
    await ctrl.start()
    
    # 学习杀戮尖塔2教程
    result = await ctrl.learn_from_web(
        game_name="杀戮尖塔2",
        max_pages=5
    )
    
    print(f"发现教程: {result['tutorials_found']}")
    print(f"生成技能: {result['skills_generated']}")
    print(f"注册技能: {result['skills_registered']}")
    
    await ctrl.stop()

asyncio.run(main())
```

### 5.2 运行测试脚本

```bash
python scripts/test_web_learning.py
```

## 六、学习流程

```
1. 打开浏览器
   Actor: Win → "chrome" → Enter

2. 搜索游戏教程
   Actor: Ctrl+L → 输入URL → 输入关键词 → Enter

3. 遍历搜索结果
   PerceptionPipeline: OCR识别搜索结果
   Actor: 点击教程链接

4. 提取教程内容
   PerceptionPipeline: OCR识别页面文字
   LLM: 理解教程、提取步骤

5. 生成技能代码
   LLM: 根据步骤生成Python代码
   SkillSelfWriter: 安全检查、注册技能

6. 知识蒸馏
   DistillationEngine: L0→L1→L2→L3
   MemoryManager: 存储到三层记忆
```

## 七、返回结果

```python
{
    "success": True,                    # 是否成功
    "game_name": "杀戮尖塔2",           # 游戏名称
    "tutorials_found": 3,               # 发现的教程数
    "skills_generated": 15,             # 生成的技能数
    "skills_registered": 12,            # 注册的技能数
    "pages_visited": 5,                 # 访问的页面数
    "tutorial_urls": [...],             # 教程URL列表
    "errors": []                        # 错误信息
}
```

## 八、注意事项

1. **环境要求**: 需要安装pyautogui用于键鼠模拟
2. **LLM配置**: 需要配置有效的LLM API密钥
3. **浏览器**: 确保Chrome或其他浏览器已安装
4. **网络**: 需要稳定的网络连接

## 九、扩展性

可以轻松扩展支持：
- 更多搜索引擎（Google、Bing）
- 更多浏览器（Firefox、Edge）
- 不同类型的教程（视频、图文）
- 多语言支持
