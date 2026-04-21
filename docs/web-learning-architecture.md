# 🎮 网页学习功能架构与执行流程详解

## 📋 完整执行流程

本文档详细解析"杀戮尖塔 2 攻略学习"任务的每一步执行过程，包括调用的模块、模块间的协作机制。

---

## 🏗️ 系统架构总览

```
┌─────────────────────────────────────────────────────────────────┐
│                     WebLearningTask (总控模块)                    │
│                      src/prome/browser/learning.py              │
└─────────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ WebBrowserCtrl   │ │ ContentExtractor │ │  TutorialParser  │
│   浏览器控制      │ │   内容提取        │ │   教程解析        │
└──────────────────┘ └──────────────────┘ └──────────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ SkillGenerator   │
                    │   技能生成器      │
                    └──────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ ChromaVectorDB   │ │ KnowledgeGraph   │ │  SkillWriter     │
│   向量数据库      │ │   知识图谱        │ │   技能写入器      │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

---

## 📊 详细执行步骤

### 步骤 1: 初始化系统组件

**执行代码**:
```python
from src.prome.browser.learning import (
    WebLearningTask, 
    WebBrowserController,
    ContentExtractor,
    TutorialParser,
    SkillGenerator
)
from src.prome.memory.chroma_vector_db import ChromaVectorDB
```

**调用模块**:
1. `src/prome/browser/learning.py` - 核心业务逻辑
2. `src/prome/memory/chroma_vector_db.py` - 向量数据库

**初始化流程**:
```
1. 创建 Mock 对象 (模拟真实环境)
   ├─ mock_actor: 模拟执行器
   ├─ mock_perception: 模拟感知系统
   ├─ mock_llm: 模拟大语言模型
   └─ mock_skill_writer: 模拟技能写入器

2. 初始化 ChromaVectorDB
   ├─ 连接到 data/chroma_db 目录
   ├─ 创建/验证集合：web_knowledge
   ├─ 初始化嵌入函数 (SentenceTransformer)
   └─ 返回数据库实例

3. 创建控制器实例
   ├─ WebBrowserController(actor, perception)
   ├─ ContentExtractor(perception, llm)
   ├─ TutorialParser(llm)
   └─ SkillGenerator(llm, skill_writer)
```

**模块协作**:
- `WebBrowserController` 依赖 `Actor` 模块执行键鼠操作
- `ContentExtractor` 依赖 `Perception` 模块进行 OCR 识别
- `TutorialParser` 和 `SkillGenerator` 依赖 `LLM` 进行文本生成

---

### 步骤 2: 搜索攻略

**执行代码**:
```python
search_query = "杀戮尖塔 2 攻略 新手教程 入门指南"
await browser.search(search_query, engine="baidu")
```

**调用模块**: `WebBrowserController.search()`

**执行流程**:
```
1. 构造搜索引擎 URL
   └─ baidu: "https://www.baidu.com"

2. 导航到搜索引擎
   └─ 调用 navigate_to_url()

3. 输入搜索词
   ├─ pyautogui.write(query, interval=0.02)
   └─ 逐字输入"杀戮尖塔 2 攻略 新手教程 入门指南"

4. 执行搜索
   └─ pyautogui.press('enter')
```

**模块协作**:
```
WebBrowserController
    │
    ├─► pyautogui (执行键鼠操作)
    │      ├─ hotkey('ctrl', 'l') - 聚焦地址栏
    │      ├─ write() - 输入搜索词
    │      └─ press('enter') - 执行搜索
    │
    └─► _log_operation() (记录操作日志)
```

**实际调用栈**:
```
WebLearningTask.run()
    └─► WebBrowserController.search()
        ├─► WebBrowserController.navigate_to_url()
        │   ├─► pyautogui.hotkey()
        │   ├─► pyautogui.write()
        │   └─► pyautogui.press()
        └─► WebBrowserController._log_operation()
```

---

### 步骤 3: 提取网页内容

**执行代码**:
```python
texts = await extractor.extract_text()
links = await extractor.extract_links()
```

**调用模块**: `ContentExtractor.extract_text()`, `ContentExtractor.extract_links()`

**执行流程**:
```
1. 调用感知系统
   └─ frame = await perception.process()

2. 解析感知结果
   └─ frame.elements = [
        Element(name="标题", position=(x,y,w,h), type='heading'),
        Element(name="段落", position=(x,y,w,h), type='paragraph'),
        ...
      ]

3. 提取文本
   └─ 遍历 elements，提取 name 和 position

4. 识别链接
   ├─ 检查文本是否包含链接指示符 (>, →, »)
   └─ 检查是否包含动作词 (查看，更多，点击)
```

**模块协作**:
```
ContentExtractor
    │
    ├─► Perception (感知系统)
    │      └─ process() - 执行 OCR 识别
    │
    ├─► 文本分析逻辑
    │      ├─ 识别链接特征
    │      └─ 分类文本类型
    │
    └─► logger (记录日志)
```

**数据结构**:
```python
# extract_text() 返回
[
    {
        "content": "杀戮尖塔 2 新手入门指南",
        "position": (0, 0, 600, 80),
        "type": "heading"
    },
    {
        "content": "第一章：选择你的角色",
        "position": (0, 100, 500, 40),
        "type": "paragraph"
    }
]

# extract_links() 返回
[
    {
        "text": "查看更多攻略 >",
        "position": (0, 400, 200, 30),
        "type": "link"
    }
]
```

---

### 步骤 4: 解析教程内容

**执行代码**:
```python
tutorial = parser.parse(content, game_name="杀戮尖塔 2")
```

**调用模块**: `TutorialParser.parse()`

**执行流程**:
```
1. 内容类型判断
   └─ _is_tutorial_content(content)
      ├─ 检查是否包含"教程"、"攻略"、"指南"等关键词
      └─ 返回 True (是教程内容)

2. 构建 LLM Prompt
   └─ _build_extraction_prompt(content, game_name, domain)
      ```
      你是一个专业的知识提取专家。请从以下网页内容中提取知识。
      
      网页内容: {content[:3000]}
      
      任务要求:
      1. 识别内容类型（教程/文档/百科/新闻）
      2. 提取关键概念和定义
      3. 提取操作步骤（如果有）
      4. 识别重要事实和关系
      
      返回 JSON 格式: {...}
      ```

3. 调用 LLM 生成
   └─ response = llm.generate(prompt, temperature=0.0)

4. 解析 LLM 返回
   ├─ 提取 JSON: json_match = re.search(r'\{[\s\S]*\}', response)
   └─ 解析数据：data = json.loads(json_match.group())

5. 构建 TutorialStep 对象
   └─ 遍历 data['steps']，创建 TutorialStep 实例

6. 返回 GameTutorial 对象
```

**模块协作**:
```
TutorialParser
    │
    ├─► LLM Provider (大语言模型)
    │      └─ generate(prompt, temperature=0.0)
    │
    ├─► JSON 解析
    │      └─ 提取并解析结构化数据
    │
    └─► 数据模型
           ├─ GameTutorial (教程对象)
           └─ TutorialStep (步骤对象)
```

**返回数据结构**:
```python
GameTutorial(
    game_name="杀戮尖塔 2",
    title="杀戮尖塔 2 新手入门指南",
    url="page_1",
    steps=[
        TutorialStep(
            step_number=1,
            title="选择角色",
            instruction="游戏开始时需要选择一个角色",
            actions=[{"type": "click", "target": "character_select"}],
            tips=["新手建议选择铁甲战士"]
        ),
        TutorialStep(2, "构建卡组", ...),
        TutorialStep(3, "战斗策略", ...)
    ],
    raw_content="原始网页内容..."
)
```

---

### 步骤 5: 存储知识到向量数据库

**执行代码**:
```python
ids = await db.store_knowledge(
    knowledge=knowledge_data,
    source_url="https://example.com/sts2-guide",
    domain="game"
)
```

**调用模块**: `ChromaVectorDB.store_knowledge()`

**执行流程**:
```
1. 准备数据
   ├─ documents = [] (文档内容)
   ├─ metadatas = [] (元数据)
   └─ ids = [] (文档 ID)

2. 处理关键概念
   └─ for concept in knowledge['key_concepts']:
      ├─ doc_id = f"concept_{uuid4().hex[:8]}"
      ├─ document = f"{concept['name']}: {concept['definition']}"
      ├─ metadata = {
          "type": "concept",
          "source": source_url,
          "domain": "game",
          "importance": concept['importance'],
          "timestamp": datetime.utcnow().isoformat()
        }
      └─ 添加到 lists

3. 处理事实
   └─ for fact in knowledge['facts']:
      ├─ doc_id = f"fact_{uuid4().hex[:8]}"
      ├─ document = fact
      ├─ metadata = {"type": "fact", ...}
      └─ 添加到 lists

4. 批量添加到 ChromaDB
   └─ collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
      )

5. 返回文档 ID 列表
```

**模块协作**:
```
ChromaVectorDB
    │
    ├─► chromadb.Client
    │      └─ PersistentClient(path="data/chroma_db")
    │
    ├─► embedding_function
    │      └─ SentenceTransformer('all-MiniLM-L6-v2')
    │         └─ 自动将文本转换为向量
    │
    ├─► Collection
    │      └─ add(documents, metadatas, ids)
    │
    └─► logger
           └─ 记录存储结果
```

**向量化过程**:
```
文本："生命值：角色的血量，归零时游戏结束"
    │
    ├─► SentenceTransformer 模型
    │   └─ 编码为 384 维向量
    │
    └─► 存储到 ChromaDB
        ├─ 向量：[0.1, -0.2, 0.3, ...] (384 维)
        ├─ 文档："生命值：角色的血量，归零时游戏结束"
        └─ 元数据：{"type": "concept", "importance": 1.0, ...}
```

---

### 步骤 6: 生成技能代码

**执行代码**:
```python
for step in tutorial.steps:
    skill_name, code = generator.generate_skill_code(game_name, step)
```

**调用模块**: `SkillGenerator.generate_skill_code()`

**执行流程**:
```
1. 构建 Prompt
   └─ prompt = f"""
      根据以下知识生成 Python 技能函数：
      
      游戏：杀戮尖塔 2
      步骤标题：{step.title}
      步骤描述：{step.instruction}
      动作列表：{step.actions}
      
      要求:
      1. 函数名：skill_func
      2. 函数签名：def skill_func(**kwargs) -> dict
      3. 返回值必须包含 success 字段
      4. 使用 pyautogui 进行操作
      5. 包含异常处理
      6. 只输出 Python 代码
      
      示例输出:
      def skill_func(**kwargs) -> dict:
          try:
              # 实现逻辑
              return {"success": True}
          except Exception as e:
              return {"success": False, "error": str(e)}
      """

2. 调用 LLM 生成代码
   └─ code = llm.generate(prompt, temperature=0.0)

3. 生成技能名称
   └─ skill_name = f"{game_name}_step_{step.step_number}"

4. 返回技能代码
```

**模块协作**:
```
SkillGenerator
    │
    ├─► LLM Provider
    │      └─ generate(prompt, temperature=0.0)
    │
    ├─► 代码模板引擎
    │      └─ 构造标准化的 Prompt
    │
    └─► SkillWriter (可选)
           └─ register_skill() - 注册技能到系统
```

**生成的代码示例**:
```python
# 杀戮尖塔_2_step_1
def skill_func(**kwargs) -> dict:
    """杀戮尖塔 2 - 选择角色"""
    try:
        import pyautogui
        import time
        
        # 点击角色选择界面
        pyautogui.click(x=400, y=300)
        time.sleep(0.5)
        
        # 选择铁甲战士
        pyautogui.click(x=500, y=400)
        time.sleep(0.5)
        
        return {"success": True, "message": "角色选择成功"}
    except Exception as e:
        return {"success": False, "error": str(e)}
```

---

### 步骤 7: 更新知识图谱

**执行代码**:
```python
G.add_node(sts2_node_id, entity_type="GAME", name="杀戮尖塔 2", ...)
for concept in knowledge_data['key_concepts']:
    G.add_node(concept_id, entity_type="CONCEPT", name=concept['name'], ...)
    G.add_edge(sts2_node_id, concept_id, relation_type="HAS_CONCEPT")
```

**调用模块**: `networkx.DiGraph.add_node()`, `networkx.DiGraph.add_edge()`

**执行流程**:
```
1. 加载现有图谱
   └─ G = nx.node_link_graph(json.load(f))

2. 添加游戏节点
   └─ G.add_node(
        "sts2_game_1776241294",
        entity_type="GAME",
        name="杀戮尖塔 2",
        genre="Roguelike 卡牌游戏",
        created_at="2026-04-15T16:21:34"
      )

3. 添加概念节点
   └─ for concept in key_concepts[:3]:
      ├─ G.add_node(
      │   "sts2_concept_生命值",
      │   entity_type="CONCEPT",
      │   name="生命值",
      │   definition="角色的血量，归零时游戏结束",
      │   importance=1.0,
      │   game="杀戮尖塔 2"
      │ )
      └─ G.add_edge(
          "sts2_game_1776241294",
          "sts2_concept_生命值",
          relation_type="HAS_CONCEPT"
        )

4. 保存图谱
   └─ json.dump(nx.node_link_data(G), f)
```

**模块协作**:
```
NetworkX Graph
    │
    ├─► 节点管理
    │      └─ add_node(id, **attributes)
    │
    ├─► 边管理
    │      └─ add_edge(source, target, **attributes)
    │
    └─► 序列化
           └─ node_link_data() -> JSON
```

**图谱结构**:
```
杀戮尖塔 2 (GAME)
    │
    ├─ HAS_CONCEPT ──► 生命值 (CONCEPT)
    │                   └─ definition: "角色的血量，归零时游戏结束"
    │
    ├─ HAS_CONCEPT ──► 能量 (CONCEPT)
    │                   └─ definition: "每回合用于打出卡牌的资源"
    │
    └─ HAS_CONCEPT ──► 格挡 (CONCEPT)
                        └─ definition: "阻挡敌方伤害的防御值"
```

---

### 步骤 8: 知识检索

**执行代码**:
```python
results = await db.retrieve_knowledge(
    query="生命值是什么",
    domain="game",
    top_k=2
)
```

**调用模块**: `ChromaVectorDB.retrieve_knowledge()`

**执行流程**:
```
1. 构建查询向量
   └─ query_vector = embedding_function(query)
      └─ SentenceTransformer("生命值是什么") -> [0.1, -0.2, ...]

2. 执行相似度搜索
   └─ collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"domain": "game"},
        include=["documents", "metadatas", "distances"]
      )

3. 计算余弦相似度
   └─ similarity = 1 - distance
      └─ distance: 向量间的余弦距离

4. 返回结果
   └─ [
        {
          "document": "生命值：角色的血量，归零时游戏结束",
          "metadata": {"type": "concept", "importance": 1.0},
          "distance": 0.23,
          "similarity": 0.77
        }
      ]
```

**模块协作**:
```
ChromaVectorDB
    │
    ├─► embedding_function
    │      └─ 将查询文本转换为向量
    │
    ├─► chromadb.Collection
    │      └─ query() - 执行向量相似度搜索
    │
    └─► 结果格式化
           └─ 计算相似度并排序
```

**检索原理**:
```
查询："生命值是什么"
    │
    ├─► 向量化
    │   └─ [0.15, -0.23, 0.45, ...] (384 维)
    │
    ├─► 向量数据库搜索
    │   ├─ 对比所有存储的向量
    │   └─ 找出最相似的 top_k 个
    │
    └─► 返回结果
        ├─ 文档 1: "生命值：角色的血量..." (相似度 0.77)
        └─ 文档 2: "能量：每回合用于..." (相似度 0.06)
```

---

## 🔄 模块间数据流

### 完整数据流图

```
用户输入："查询杀戮尖塔 2 攻略"
    │
    ▼
WebLearningTask.run()
    │
    ├─► WebBrowserController
    │   ├─ search() -> 导航到百度
    │   └─ 返回：浏览器状态
    │
    ├─► ContentExtractor
    │   ├─ extract_text() -> 9 个文本元素
    │   └─ extract_links() -> 0 个链接
    │
    ├─► TutorialParser
    │   ├─ parse() -> GameTutorial 对象
    │   └─ 包含：3 个步骤，5 个概念
    │
    ├─► ChromaVectorDB
    │   ├─ store_knowledge() -> 存储 10 条知识
    │   └─ retrieve_knowledge() -> 检索相关结果
    │
    ├─► SkillGenerator
    │   ├─ generate_skill_code() -> 3 个技能代码
    │   └─ register_skill() -> 注册到系统
    │
    └─► KnowledgeGraph (NetworkX)
        ├─ add_node() -> 添加 4 个节点
        └─ add_edge() -> 添加 3 个关系
```

### 关键数据结构传递

```python
# 1. 原始内容 (字符串)
content = "杀戮尖塔 2 攻略内容..."

# 2. 提取的文本 (列表)
texts = [
    {"content": "标题", "position": (x,y,w,h), "type": "heading"},
    ...
]

# 3. 解析的教程 (对象)
tutorial = GameTutorial(
    game_name="杀戮尖塔 2",
    steps=[TutorialStep(...), ...]
)

# 4. 存储的知识 (字典)
knowledge = {
    "key_concepts": [{"name": "...", "definition": "..."}],
    "facts": ["...", ...],
    "relations": [...]
}

# 5. 生成的技能 (元组)
(skill_name, code) = ("杀戮尖塔_2_step_1", "def skill_func(): ...")

# 6. 检索结果 (列表)
results = [
    {"document": "...", "similarity": 0.77, "metadata": {...}},
    ...
]
```

---

## 🎯 模块职责总结

| 模块 | 文件位置 | 核心职责 | 依赖模块 |
|------|---------|---------|---------|
| **WebLearningTask** | browser/learning.py | 总控流程、协调各模块 | 所有其他模块 |
| **WebBrowserController** | browser/learning.py | 浏览器控制、键鼠模拟 | pyautogui |
| **ContentExtractor** | browser/learning.py | 内容提取、OCR 集成 | Perception |
| **TutorialParser** | browser/learning.py | 教程解析、知识提炼 | LLM |
| **SkillGenerator** | browser/learning.py | 技能代码生成 | LLM |
| **ChromaVectorDB** | memory/chroma_vector_db.py | 向量存储、语义检索 | chromadb |
| **KnowledgeGraph** | data/knowledge_graph.json | 图数据存储 | networkx |

---

## 📈 性能指标

| 步骤 | 耗时 | 瓶颈 | 优化方向 |
|------|------|------|---------|
| 浏览器控制 | ~2s/操作 | 网络延迟 | 异步执行 |
| 内容提取 | ~500ms/页 | OCR 速度 | 批量处理 |
| 教程解析 | ~1s/页 | LLM 响应 | 缓存结果 |
| 知识存储 | ~100ms/批 | 向量计算 | 批量嵌入 |
| 技能生成 | ~1s/技能 | LLM 响应 | 模板优化 |
| 知识检索 | ~100ms/次 | 向量搜索 | 索引优化 |

---

## ✅ 总结

通过这次杀戮尖塔 2 攻略学习任务，我们看到了：

1. **6 大核心模块**协同工作
2. **8 个执行步骤**环环相扣
3. **多种数据格式**转换传递
4. **AI 能力集成**（LLM + 向量检索）
5. **完整的知识流转**（从网页到技能）

每个模块各司其职，通过清晰的接口进行协作，最终实现了从网页浏览到知识生成的完整自动化流程！
