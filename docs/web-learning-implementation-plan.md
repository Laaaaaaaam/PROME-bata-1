# PROME 网页学习功能实施与实验计划

## 📋 文档信息

| 项目 | 内容 |
|------|------|
| **文档版本** | 1.0.0 |
| **创建日期** | 2026-04-15 |
| **最后更新** | 2026-04-15 |
| **文档类型** | 实施与实验计划 |
| **适用范围** | PROME 网页学习模块 |

---

## 🎯 项目概述

### 1.1 项目目标

实现 PROME 系统自主浏览网页、学习知识并存储到本地数据库的完整功能，包括：
- 自主浏览网页并提取知识
- 使用 LLM 理解和解析内容
- 存储到向量数据库和知识图谱
- 通过蒸馏系统提炼知识
- 生成可执行技能

### 1.2 核心价值

1. **自主学习能力** - Agent 可从互联网获取新知识
2. **知识沉淀** - 学习成果持久化存储到本地数据库
3. **知识复用** - 通过检索系统快速复用已学知识
4. **自我进化** - 将知识转化为可执行技能

### 1.3 技术基础

基于 PROME 现有六大核心模块：
- ✅ 感知管道（PerceptionPipeline）- OCR 识别
- ✅ 三脑架构（Actor）- 键鼠操作
- ✅ 世界状态图（GraphManager）- 状态记录
- ✅ 记忆系统（MemoryManager）- 知识存储
- ✅ LLM（LLMProvider）- 内容理解
- ✅ 蒸馏系统（DistillationEngine）- 知识提炼

---

## 📊 实施计划

### 2.1 实施阶段总览

```
阶段一：环境准备与基础配置 (Week 1)
    ↓
阶段二：网页浏览功能实现 (Week 2-3)
    ↓
阶段三：知识存储系统搭建 (Week 4-5)
    ↓
阶段四：知识蒸馏与技能生成 (Week 6-7)
    ↓
阶段五：系统集成与优化 (Week 8)
    ↓
阶段六：实验验证与评估 (Week 9-10)
```

---

## 🔧 阶段一：环境准备与基础配置

### 1.1 任务清单

| 任务 ID | 任务名称 | 优先级 | 工作量 | 负责人 | 状态 |
|---------|----------|--------|--------|--------|------|
| T001 | Python 环境检查 | P0 | 2h | 开发工程师 | 待开始 |
| T002 | 依赖库安装 | P0 | 4h | 开发工程师 | 待开始 |
| T003 | 数据库初始化 | P0 | 4h | 开发工程师 | 待开始 |
| T004 | 配置文件调整 | P0 | 2h | 开发工程师 | 待开始 |
| T005 | 基础功能测试 | P0 | 4h | 测试工程师 | 待开始 |

### 1.2 执行步骤

#### T001: Python 环境检查

**目标**: 确保 Python 环境满足要求

**步骤**:
```bash
# 1. 检查 Python 版本
python --version
# 要求：Python 3.9+

# 2. 检查 pip 版本
pip --version

# 3. 检查虚拟环境
python -m venv --help
```

**验证标准**:
- [ ] Python 版本 >= 3.9
- [ ] pip 可用
- [ ] 虚拟环境创建成功

---

#### T002: 依赖库安装

**目标**: 安装所有必需的依赖库

**步骤**:
```bash
# 1. 进入项目目录
cd e:\PROME

# 2. 安装核心依赖
pip install -r requirements.txt

# 3. 验证关键库
python -c "import chromadb; import pyautogui; import paddleocr; print('OK')"
```

**必需依赖**:
```txt
chromadb>=0.4.0          # 向量数据库
pyautogui>=0.9.53        # 浏览器自动化
paddlepaddle>=2.5.0      # OCR 引擎
paddleocr>=2.7.0         # OCR 工具
neo4j>=5.0.0            # 图数据库（可选）
networkx>=3.0           # 图论库（Neo4j 替代方案）
```

**验证标准**:
- [ ] 所有依赖安装成功
- [ ] 无版本冲突
- [ ] 导入测试通过

---

#### T003: 数据库初始化

**目标**: 初始化向量数据库和图数据库

**步骤**:
```bash
# 1. 运行数据库初始化脚本
python scripts/db_init.py

# 2. 验证数据库文件
dir data\chroma_db
dir data\vector_db.json

# 3. (可选) 启动 Neo4j
# 如使用 Neo4j，需单独安装并配置
```

**验证标准**:
- [ ] ChromaDB 目录创建成功
- [ ] SQLite 数据库初始化
- [ ] 数据库连接测试通过

---

#### T004: 配置文件调整

**目标**: 根据实验需求配置系统参数

**配置文件**: `e:\PROME\prome-claw\prome.config.yaml`

**配置内容**:
```yaml
# 知识学习配置
web_learning:
  max_pages: 10              # 最多访问页面数
  scroll_times: 3            # 每页滚动次数
  extraction_timeout: 30     # 内容提取超时 (秒)
  
# 向量数据库配置
vector_db:
  persist_directory: "data/chroma_db"
  embedding_model: "all-MiniLM-L6-v2"
  top_k: 5
  
# 知识图谱配置 (可选)
graph_db:
  use_networkx: true         # 使用 NetworkX 替代 Neo4j
  networkx_path: "data/knowledge_graph.json"
  
# LLM 配置
llm:
  model: "glm-4.7-flash"
  temperature: 0.0           # 知识提取使用低温
  max_tokens: 4096
```

**验证标准**:
- [ ] 配置文件语法正确
- [ ] 路径配置正确
- [ ] 参数合理

---

#### T005: 基础功能测试

**目标**: 验证各模块基础功能

**测试脚本**:
```python
# tests/test_web_learning_base.py
import asyncio
from src.prome.browser.learning import WebBrowserController, ContentExtractor
from src.prome.memory.chroma_vector_db import ChromaVectorDB

async def test_browser_controller():
    """测试浏览器控制器"""
    # TODO: 实现测试逻辑
    pass

async def test_content_extraction():
    """测试内容提取"""
    # TODO: 实现测试逻辑
    pass

def test_vector_db():
    """测试向量数据库"""
    # TODO: 实现测试逻辑
    pass

if __name__ == "__main__":
    # 运行测试
    asyncio.run(test_browser_controller())
    asyncio.run(test_content_extraction())
    test_vector_db()
```

**验证标准**:
- [ ] 浏览器控制测试通过
- [ ] 内容提取测试通过
- [ ] 向量数据库测试通过

---

### 1.3 阶段一交付物

| 交付物 | 说明 | 验收标准 |
|--------|------|----------|
| 环境检查报告 | Python 环境和依赖清单 | 所有依赖可用 |
| 数据库文件 | 初始化的数据库 | 可正常读写 |
| 配置文件 | 调整后的配置 | 参数合理 |
| 测试报告 | 基础功能测试结果 | 通过率 100% |

---

## 🌐 阶段二：网页浏览功能实现

### 2.1 任务清单

| 任务 ID | 任务名称 | 优先级 | 工作量 | 负责人 | 状态 |
|---------|----------|--------|--------|--------|------|
| T006 | WebBrowserController 增强 | P0 | 8h | 后端开发 | 待开始 |
| T007 | ContentExtractor 优化 | P0 | 8h | 后端开发 | 待开始 |
| T008 | TutorialParser 实现 | P0 | 12h | AI 工程师 | 待开始 |
| T009 | 网页导航逻辑实现 | P0 | 8h | 后端开发 | 待开始 |
| T010 | 错误处理与重试机制 | P1 | 6h | 后端开发 | 待开始 |
| T011 | 单元测试编写 | P1 | 8h | 测试工程师 | 待开始 |

### 2.2 详细设计

#### T006: WebBrowserController 增强

**目标**: 实现完整的浏览器控制功能

**实现文件**: `src/prome/browser/learning.py`

**核心功能**:
```python
class WebBrowserController:
    """浏览器控制器 - 增强版"""
    
    async def open_browser(self, browser: str = "chrome") -> bool:
        """打开浏览器"""
        pass
    
    async def navigate_to_url(self, url: str) -> bool:
        """导航到指定 URL"""
        pass
    
    async def search(self, query: str, engine: str = "baidu") -> bool:
        """搜索引擎搜索"""
        pass
    
    async def scroll_page(self, direction: str = "down", times: int = 1) -> None:
        """滚动页面"""
        pass
    
    async def click_element(self, selector: str) -> bool:
        """点击元素（支持 CSS 选择器）"""
        pass
    
    async def get_current_url(self) -> str:
        """获取当前 URL"""
        pass
    
    async def take_screenshot(self, path: str) -> str:
        """截取屏幕截图"""
        pass
    
    async def close_browser(self) -> bool:
        """关闭浏览器"""
        pass
```

**实现要点**:
1. 使用 pyautogui 模拟键鼠操作
2. 添加操作延迟和重试机制
3. 支持多种浏览器（Chrome, Edge, Firefox）
4. 记录操作日志

**代码示例**:
```python
async def click_element(self, selector: str) -> bool:
    """点击元素 - 使用 OCR 定位"""
    import pyautogui
    
    # 1. 截取屏幕
    frame = await self.perception.process()
    
    # 2. 查找匹配的元素
    for element in frame.elements:
        if selector in element.name:
            # 3. 计算点击位置
            pos = element.position
            x = pos[0] + pos[2] // 2
            y = pos[1] + pos[3] // 2
            
            # 4. 执行点击
            pyautogui.click(x, y)
            await asyncio.sleep(0.5)
            return True
    
    return False
```

**验证标准**:
- [ ] 支持打开/关闭浏览器
- [ ] 支持 URL 导航
- [ ] 支持搜索引擎
- [ ] 支持页面滚动
- [ ] 支持元素点击
- [ ] 操作日志完整

---

#### T007: ContentExtractor 优化

**目标**: 实现高效的网页内容提取

**实现文件**: `src/prome/browser/learning.py`

**核心功能**:
```python
class ContentExtractor:
    """内容提取器 - 增强版"""
    
    def __init__(self, perception, llm_provider=None):
        self.perception = perception
        self.llm = llm_provider
    
    async def extract_text(self) -> List[Dict[str, Any]]:
        """提取屏幕文字"""
        pass
    
    async def extract_structured_content(self) -> Dict[str, Any]:
        """提取结构化内容（标题、段落、列表）"""
        pass
    
    async def find_clickable_elements(self, keywords: List[str]) -> List[Dict]:
        """查找可点击元素"""
        pass
    
    async def get_page_hierarchy(self) -> List[Dict]:
        """获取页面层级结构"""
        pass
    
    async def extract_links(self) -> List[Dict]:
        """提取页面链接"""
        pass
```

**实现要点**:
1. 使用 OCR 提取文字
2. 使用 LLM 识别内容结构
3. 提取标题、段落、列表等结构化信息
4. 识别可点击的链接和按钮

**代码示例**:
```python
async def extract_structured_content(self) -> Dict[str, Any]:
    """提取结构化内容"""
    # 1. 使用 OCR 提取文字
    texts = await self.extract_text()
    content = "\n".join([t["content"] for t in texts])
    
    # 2. 使用 LLM 识别结构
    prompt = f"""分析以下网页内容，提取结构化信息：
    
{content}

请以 JSON 格式返回：
{{
    "title": "页面标题",
    "headings": ["标题 1", "标题 2"],
    "paragraphs": ["段落 1", "段落 2"],
    "lists": [["列表项 1", "列表项 2"]],
    "links": ["链接文本 1", "链接文本 2"]
}}
"""
    response = self.llm.generate(prompt, temperature=0.0)
    
    # 3. 解析 JSON 返回
    return json.loads(response)
```

**验证标准**:
- [ ] 文字提取准确率 > 90%
- [ ] 结构化内容识别正确
- [ ] 链接提取完整
- [ ] 处理速度快（<5 秒/页）

---

#### T008: TutorialParser 实现

**目标**: 使用 LLM 解析教程内容并提取步骤

**实现文件**: `src/prome/browser/learning.py`

**核心功能**:
```python
class TutorialParser:
    """教程解析器"""
    
    def __init__(self, llm_provider):
        self.llm = llm_provider
    
    def parse(self, content: str, domain: str = "game") -> Optional[GameTutorial]:
        """解析教程内容"""
        pass
    
    def extract_steps(self, content: str) -> List[TutorialStep]:
        """提取操作步骤"""
        pass
    
    def identify_key_concepts(self, content: str) -> List[Dict]:
        """识别关键概念"""
        pass
    
    def _is_tutorial_content(self, text: str) -> bool:
        """判断是否为教程内容"""
        pass
```

**Prompt 设计**:
```python
prompt = f"""你是一个专业的知识提取专家。请从以下网页内容中提取知识。

网页内容:
{content[:3000]}

任务要求:
1. 识别内容类型（教程/文档/百科/新闻）
2. 提取关键概念和定义
3. 提取操作步骤（如果有）
4. 识别重要事实和关系

返回格式:
{{
    "content_type": "tutorial|documentation|encyclopedia|news",
    "domain": "领域",
    "title": "标题",
    "key_concepts": [
        {{"name": "概念名", "definition": "定义", "importance": 0.9}}
    ],
    "steps": [
        {{"order": 1, "title": "步骤标题", "description": "详细描述"}}
    ],
    "facts": ["重要事实 1", "重要事实 2"],
    "relations": [
        {{"from": "概念 A", "to": "概念 B", "relation": "属于"}}
    ]
}}

请直接返回 JSON:"""
```

**验证标准**:
- [ ] 内容类型识别准确率 > 90%
- [ ] 关键概念提取完整
- [ ] 步骤提取正确
- [ ] JSON 格式正确

---

#### T009: 网页导航逻辑实现

**目标**: 实现智能的网页导航和遍历逻辑

**实现文件**: `src/prome/browser/learning.py`

**核心逻辑**:
```python
class WebLearningTask:
    """网页学习任务"""
    
    async def navigate_and_collect(self, start_url: str, max_pages: int = 10) -> WebLearningResult:
        """导航并收集知识"""
        
        visited_urls = set()
        to_visit = [start_url]
        
        while len(visited_urls) < max_pages and to_visit:
            # 1. 获取下一个 URL
            current_url = to_visit.pop(0)
            
            # 2. 导航到页面
            await self.browser.navigate_to_url(current_url)
            
            # 3. 提取内容
            content = await self.extractor.get_page_content()
            
            # 4. 解析知识
            knowledge = self.parser.parse(content)
            
            # 5. 存储知识
            await self.store_knowledge(knowledge, current_url)
            
            # 6. 提取新链接
            links = await self.extractor.extract_links()
            for link in links[:5]:  # 限制每页提取的链接数
                if link not in visited_urls:
                    to_visit.append(link)
            
            # 7. 标记已访问
            visited_urls.add(current_url)
        
        return WebLearningResult(
            pages_visited=len(visited_urls),
            knowledge_items=len(self.collected_knowledge)
        )
```

**验证标准**:
- [ ] 支持深度优先遍历
- [ ] 支持广度优先遍历
- [ ] 避免重复访问
- [ ] 支持最大页数限制

---

#### T010: 错误处理与重试机制

**目标**: 实现健壮的错误处理

**实现要点**:
```python
class WebBrowserController:
    async def navigate_to_url(self, url: str, max_retries: int = 3) -> bool:
        """导航到 URL，带重试机制"""
        
        for attempt in range(max_retries):
            try:
                # 执行导航
                result = await self._do_navigate(url)
                if result:
                    return True
                    
            except Exception as e:
                logger.warning(f"Navigation attempt {attempt + 1} failed: {e}")
                await asyncio.sleep(2 ** attempt)  # 指数退避
        
        return False
```

**错误类型处理**:
| 错误类型 | 处理策略 | 重试次数 |
|----------|----------|----------|
| 网络超时 | 等待后重试 | 3 |
| 元素未找到 | 滚动页面后重试 | 2 |
| 浏览器崩溃 | 重启浏览器 | 1 |
| 内容提取失败 | 使用备用方法 | 2 |

**验证标准**:
- [ ] 所有异常被捕获和记录
- [ ] 重试机制有效
- [ ] 错误日志完整

---

### 2.3 阶段二交付物

| 交付物 | 说明 | 验收标准 |
|--------|------|----------|
| WebBrowserController | 浏览器控制模块 | 功能完整，测试通过 |
| ContentExtractor | 内容提取模块 | 提取准确率>90% |
| TutorialParser | 教程解析模块 | 解析正确 |
| 导航逻辑 | 网页遍历逻辑 | 支持 DFS/BFS |
| 错误处理 | 异常处理机制 | 健壮性强 |
| 单元测试 | 测试用例集 | 覆盖率>80% |

---

## 💾 阶段三：知识存储系统搭建

### 3.1 任务清单

| 任务 ID | 任务名称 | 优先级 | 工作量 | 负责人 | 状态 |
|---------|----------|--------|--------|--------|------|
| T012 | 向量数据库存储实现 | P0 | 8h | 后端开发 | 待开始 |
| T013 | 知识图谱存储实现 | P0 | 12h | 后端开发 | 待开始 |
| T014 | 世界状态图记录 | P1 | 6h | 后端开发 | 待开始 |
| T015 | 知识索引与检索 | P0 | 8h | 后端开发 | 待开始 |
| T016 | 存储性能优化 | P1 | 6h | 性能工程师 | 待开始 |

### 3.2 详细设计

#### T012: 向量数据库存储实现

**目标**: 将知识存储到 ChromaDB

**实现文件**: `src/prome/memory/chroma_vector_db.py`

**核心功能**:
```python
class ChromaVectorDB:
    """向量数据库 - 增强版"""
    
    async def store_knowledge(
        self,
        knowledge: Dict[str, Any],
        source_url: str,
        domain: str = "general"
    ) -> str:
        """存储知识到向量数据库"""
        
        # 1. 准备文档内容
        documents = []
        metadatas = []
        ids = []
        
        # 存储关键概念
        for concept in knowledge.get("key_concepts", []):
            doc_id = f"concept_{uuid4().hex[:8]}"
            documents.append(f"{concept['name']}: {concept['definition']}")
            metadatas.append({
                "type": "concept",
                "source": source_url,
                "domain": domain,
                "importance": concept.get("importance", 0.5),
                "timestamp": datetime.utcnow().isoformat()
            })
            ids.append(doc_id)
        
        # 存储事实
        for i, fact in enumerate(knowledge.get("facts", [])):
            doc_id = f"fact_{uuid4().hex[:8]}"
            documents.append(fact)
            metadatas.append({
                "type": "fact",
                "source": source_url,
                "domain": domain,
                "timestamp": datetime.utcnow().isoformat()
            })
            ids.append(doc_id)
        
        # 2. 批量添加到 ChromaDB
        if documents:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
        
        return ids[0] if ids else None
    
    async def retrieve_knowledge(
        self,
        query: str,
        domain: Optional[str] = None,
        knowledge_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """检索知识"""
        
        # 构建过滤条件
        where = {}
        if domain:
            where["domain"] = domain
        if knowledge_type:
            where["type"] = knowledge_type
        
        # 执行查询
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where if where else None
        )
        
        # 格式化返回
        return self._format_results(results)
```

**验证标准**:
- [ ] 支持知识存储
- [ ] 支持按领域过滤
- [ ] 支持按类型过滤
- [ ] 检索准确率高
- [ ] 检索延迟 < 100ms

---

#### T013: 知识图谱存储实现

**目标**: 将结构化知识存储到图数据库

**实现文件**: `src/prome/memory/graph_db.py`

**核心功能**:
```python
class KnowledgeGraph:
    """知识图谱 - 增强版"""
    
    async def store_knowledge_graph(
        self,
        knowledge: Dict[str, Any],
        source_url: str
    ) -> Dict[str, str]:
        """存储知识到图数据库"""
        
        node_ids = {}
        
        # 1. 创建概念节点
        for concept in knowledge.get("key_concepts", []):
            node_id = self.add_node(
                entity_type="KNOWLEDGE",
                properties={
                    "name": concept["name"],
                    "definition": concept["definition"],
                    "importance": concept.get("importance", 0.5),
                    "source": source_url,
                    "type": "concept",
                    "created_at": datetime.utcnow().isoformat()
                }
            )
            node_ids[concept["name"]] = node_id
        
        # 2. 创建关系
        for relation in knowledge.get("relations", []):
            from_node = node_ids.get(relation["from"])
            to_node = node_ids.get(relation["to"])
            
            if from_node and to_node:
                self.add_relation(
                    from_node=from_node,
                    to_node=to_node,
                    relation_type=relation["relation"].upper(),
                    properties={
                        "source": source_url,
                        "created_at": datetime.utcnow().isoformat()
                    }
                )
        
        # 3. 存储事实（作为属性节点）
        for fact in knowledge.get("facts", []):
            self.add_node(
                entity_type="FACT",
                properties={
                    "content": fact,
                    "source": source_url,
                    "created_at": datetime.utcnow().isoformat()
                }
            )
        
        return node_ids
    
    async def query_knowledge(
        self,
        concept_name: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """查询概念及其关联知识"""
        
        # 查找概念节点
        results = self.query(
            "MATCH (n:KNOWLEDGE {name: $name}) RETURN n",
            {"name": concept_name}
        )
        
        if not results:
            return None
        
        node_id = results[0]["n"]["id"]
        
        # 获取关联节点
        subgraph = self.get_subgraph(node_id, depth)
        
        return {
            "concept": results[0]["n"],
            "related": subgraph,
            "facts": self._get_related_facts(node_id)
        }
```

**验证标准**:
- [ ] 支持概念节点创建
- [ ] 支持关系创建
- [ ] 支持事实存储
- [ ] 图谱查询正确
- [ ] 查询延迟 < 500ms

---

#### T014: 世界状态图记录

**目标**: 记录学习过程中的状态

**实现文件**: `src/prome/world_state/graph_manager.py`

**核心功能**:
```python
class GraphManager:
    """世界状态图管理器"""
    
    async def record_learning_state(
        self,
        url: str,
        content_summary: str,
        knowledge_extracted: bool,
        timestamp: datetime = None
    ) -> str:
        """记录学习状态"""
        
        from ..world_state.state_node import Element, ElementType
        
        # 创建状态元素
        elements = [
            Element(
                type=ElementType.TEXT,
                name=f"URL: {url}",
                position=(0, 0, 800, 20),
                affordances=[]
            ),
            Element(
                type=ElementType.TEXT,
                name=f"内容摘要：{content_summary[:100]}",
                position=(0, 20, 800, 40),
                affordances=[]
            )
        ]
        
        # 计算状态 ID
        from ..world_state.simhash_utils import compute_state_id
        state_id = compute_state_id(elements, ["web_learning", url])
        
        # 添加到图
        await self.add_state_node(
            state_id=state_id,
            elements=elements,
            env=["web_learning", "knowledge_acquisition"],
            metadata={
                "url": url,
                "knowledge_extracted": knowledge_extracted,
                "timestamp": timestamp or datetime.utcnow()
            }
        )
        
        return state_id
```

**验证标准**:
- [ ] 状态记录完整
- [ ] 状态 ID 计算正确
- [ ] 支持状态查询

---

#### T015: 知识索引与检索

**目标**: 实现高效的知识检索

**实现文件**: `src/prome/memory/manager.py`

**核心功能**:
```python
class MemoryManager:
    """记忆管理器 - 统一检索接口"""
    
    async def search_knowledge(
        self,
        query: str,
        domain: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """统一知识检索接口"""
        
        # 1. 从向量数据库检索
        vector_results = await self.vector_db.retrieve_knowledge(
            query=query,
            domain=domain,
            top_k=top_k
        )
        
        # 2. 从知识图谱检索
        graph_results = []
        for item in vector_results[:3]:  # 对前 3 个结果进行图谱查询
            if item.get("type") == "concept":
                graph_result = await self.graph_db.query_knowledge(
                    concept_name=item["content"],
                    depth=1
                )
                if graph_result:
                    graph_results.append(graph_result)
        
        # 3. 从短期记忆检索
        context_results = self.context_ram.get_recent_logs(count=10)
        
        return {
            "vector_results": vector_results,
            "graph_results": graph_results,
            "context_results": context_results,
            "query": query,
            "total_results": len(vector_results) + len(graph_results)
        }
```

**验证标准**:
- [ ] 支持统一检索接口
- [ ] 多源结果融合
- [ ] 结果排序合理
- [ ] 检索速度快

---

### 3.3 阶段三交付物

| 交付物 | 说明 | 验收标准 |
|--------|------|----------|
| 向量存储模块 | ChromaDB 存储实现 | 功能完整 |
| 图谱存储模块 | 知识图谱存储实现 | 功能完整 |
| 状态记录模块 | 世界状态图记录 | 记录完整 |
| 检索接口 | 统一检索 API | 响应快，准确 |
| 性能报告 | 存储性能测试 | 延迟达标 |

---

## 🧪 阶段四：知识蒸馏与技能生成

### 4.1 任务清单

| 任务 ID | 任务名称 | 优先级 | 工作量 | 负责人 | 状态 |
|---------|----------|--------|--------|--------|------|
| T017 | 蒸馏引擎配置 | P0 | 6h | AI 工程师 | 待开始 |
| T018 | L0→L1 蒸馏实现 | P0 | 8h | AI 工程师 | 待开始 |
| T019 | L1→L2 蒸馏实现 | P1 | 8h | AI 工程师 | 待开始 |
| T020 | 技能生成器实现 | P0 | 12h | AI 工程师 | 待开始 |
| T021 | 技能注册与评估 | P0 | 8h | 后端开发 | 待开始 |

### 4.2 详细设计

#### T017: 蒸馏引擎配置

**目标**: 配置蒸馏引擎参数

**实现文件**: `src/prome/distillation/engine.py`

**配置内容**:
```python
class DistillationEngine:
    def __init__(self, ...):
        # 蒸馏配置
        self.config = {
            "l0_l1": {
                "trigger": "state_explored_room",  # 触发条件
                "batch_size": 10,                   # 批次大小
                "temperature": 0.0                  # LLM 温度
            },
            "l1_l2": {
                "trigger": "game_session_end",
                "min_sessions": 1
            },
            "l2_l3": {
                "trigger": "game_session_end",
                "min_games": 5
            }
        }
```

**验证标准**:
- [ ] 蒸馏引擎初始化成功
- [ ] 事件订阅正确
- [ ] 参数配置合理

---

#### T018: L0→L1 蒸馏实现

**目标**: 将原始网页内容提炼为房间知识

**实现文件**: `src/prome/distillation/l0_to_l1.py`

**核心逻辑**:
```python
class L0L1:
    """L0→L1 蒸馏器"""
    
    async def distill(
        self,
        state_id: str,
        env: List[str],
        app_name: str
    ) -> Optional[str]:
        """执行 L0→L1 蒸馏"""
        
        # 1. 获取原始内容（L0）
        logs = await self.store.get_logs(state_id, "L0")
        
        # 2. 使用 LLM 提炼
        prompt = f"""从以下网页学习内容中提炼核心知识点：

原始内容:
{logs}

请提炼:
1. 关键概念（不超过 5 个）
2. 核心事实（不超过 10 条）
3. 重要关系

返回 JSON 格式:"""
        
        distilled = self.llm.generate(prompt, temperature=0.0)
        
        # 3. 存储到向量数据库（L1）
        doc_id = await self.chroma.add(
            "l1_web_knowledge",
            facts=[distilled],
            meta={"state_id": state_id, "app": app_name},
            doc_id=f"l1_{state_id}"
        )
        
        return doc_id
```

**验证标准**:
- [ ] 蒸馏逻辑正确
- [ ] 提炼内容准确
- [ ] 存储成功

---

#### T020: 技能生成器实现

**目标**: 将知识转化为可执行技能

**实现文件**: `src/prome/skills/self_writer.py`

**核心逻辑**:
```python
class SkillGenerator:
    """技能生成器"""
    
    def generate_skill_code(
        self,
        knowledge: Dict[str, Any],
        step: TutorialStep
    ) -> Tuple[str, str]:
        """生成技能代码"""
        
        prompt = f"""根据以下知识生成 Python 技能函数：

知识领域：{knowledge.get('domain', 'general')}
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
        
        code = self.llm.generate(prompt, temperature=0.0)
        
        # 提取函数名
        skill_name = f"skill_{knowledge.get('domain', 'general')}_{step.step_number}"
        
        return skill_name, code
```

**验证标准**:
- [ ] 代码生成正确
- [ ] 函数签名符合要求
- [ ] 包含异常处理

---

### 4.3 阶段四交付物

| 交付物 | 说明 | 验收标准 |
|--------|------|----------|
| 蒸馏引擎 | 知识蒸馏实现 | 蒸馏成功 |
| L1 知识库 | 提炼后的知识 | 质量高 |
| 技能生成器 | 代码生成模块 | 生成可用代码 |
| 技能库 | 注册的技能 | 可执行 |

---

## 🧪 阶段五：系统集成与优化

### 5.1 任务清单

| 任务 ID | 任务名称 | 优先级 | 工作量 | 负责人 | 状态 |
|---------|----------|--------|--------|--------|------|
| T022 | 端到端集成测试 | P0 | 12h | 测试工程师 | 待开始 |
| T023 | 性能优化 | P1 | 8h | 性能工程师 | 待开始 |
| T024 | 用户界面开发 | P2 | 16h | 前端开发 | 待开始 |
| T025 | 文档编写 | P1 | 8h | 技术文档 | 待开始 |

### 5.2 集成测试方案

**测试场景**:
1. 单页学习测试
2. 多页遍历测试
3. 知识存储测试
4. 蒸馏流程测试
5. 技能生成测试

**测试脚本**:
```python
async def test_end_to_end():
    """端到端测试"""
    
    # 1. 创建学习任务
    task = WebLearningTask(...)
    
    # 2. 执行学习
    result = await task.run(
        game_name="测试游戏",
        max_pages=5
    )
    
    # 3. 验证结果
    assert result.success == True
    assert result.pages_visited >= 3
    assert result.tutorials_found >= 1
    assert result.skills_generated >= 1
    
    # 4. 验证知识存储
    knowledge = await memory_manager.search_knowledge("测试游戏")
    assert len(knowledge["vector_results"]) > 0
    
    # 5. 验证技能注册
    skills = registry.list_skills()
    assert any("测试游戏" in s for s in skills)
```

---

## 📈 阶段六：实验验证与评估

### 6.1 实验设计

#### 实验 1: 网页学习能力测试

**目标**: 验证系统能否从网页学习知识

**实验步骤**:
1. 选择 5 个游戏教程网页
2. 运行 WebLearningTask
3. 记录学习结果
4. 评估知识质量

**评估指标**:
| 指标 | 计算方法 | 目标值 |
|------|----------|--------|
| 页面访问成功率 | 成功访问数/总页数 | >90% |
| 内容提取准确率 | 正确提取数/总内容 | >85% |
| 知识提取完整率 | 提取知识点/实际知识点 | >80% |
| 技能生成成功率 | 成功技能数/总步骤数 | >70% |

---

#### 实验 2: 知识检索性能测试

**目标**: 测试知识检索的准确性和速度

**实验步骤**:
1. 向数据库添加 100 个知识点
2. 执行 50 次查询
3. 记录准确率和延迟

**评估指标**:
| 指标 | 目标值 |
|------|--------|
| 检索准确率 | >90% |
| 平均延迟 | <100ms |
| P95 延迟 | <200ms |

---

#### 实验 3: 蒸馏效果评估

**目标**: 评估知识蒸馏的质量

**实验步骤**:
1. 收集原始网页内容
2. 执行 L0→L1 蒸馏
3. 人工评估蒸馏质量

**评估指标**:
| 指标 | 目标值 |
|------|--------|
| 信息保留率 | >80% |
| 冗余消除率 | >50% |
| 可读性评分 | >4/5 |

---

### 6.2 实验报告模板

```markdown
# 网页学习功能实验报告

## 实验概述
- 实验日期：YYYY-MM-DD
- 实验人员：XXX
- 实验环境：Windows 10, Python 3.9

## 实验 1: 网页学习能力

### 实验结果
| 网页 | 访问结果 | 提取知识点 | 生成技能 |
|------|----------|------------|----------|
| URL1 | 成功 | 5 | 3 |
| URL2 | 成功 | 8 | 5 |
| ... | ... | ... | ... |

### 评估
- 页面访问成功率：95%
- 内容提取准确率：88%
- 技能生成成功率：75%

## 实验 2: 知识检索

### 结果
- 平均延迟：45ms
- 准确率：92%

## 实验 3: 蒸馏效果

### 结果
- 信息保留率：85%
- 冗余消除率：60%

## 结论
网页学习功能基本达到预期目标...
```

---

## 📊 项目里程碑

| 里程碑 | 日期 | 交付物 |
|--------|------|--------|
| M1: 环境准备完成 | Week 1 | 环境检查报告 |
| M2: 网页浏览实现 | Week 3 | 浏览器控制模块 |
| M3: 知识存储完成 | Week 5 | 向量 + 图谱存储 |
| M4: 蒸馏技能完成 | Week 7 | 蒸馏引擎 + 技能库 |
| M5: 系统集成完成 | Week 8 | 完整系统 |
| M6: 实验验证完成 | Week 10 | 实验报告 |

---

## ⚠️ 风险评估

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| OCR 识别率低 | 中 | 高 | 使用多种 OCR 引擎 |
| 网页结构复杂 | 高 | 中 | 使用 LLM 辅助解析 |
| 知识质量差 | 中 | 高 | 添加质量过滤 |
| 性能不达标 | 低 | 中 | 缓存和索引优化 |
| Neo4j 配置复杂 | 高 | 低 | 使用 NetworkX 替代 |

---

## 📚 参考文档

1. [PROME 架构文档](docs/ARCHITECTURE.md)
2. [记忆系统文档](docs/modules/memory-system.md)
3. [知识图谱文档](docs/modules/knowledge-graph.md)
4. [技能库文档](docs/modules/skill-library.md)
5. [网页学习模块](src/prome/browser/learning.py)
6. [蒸馏引擎](src/prome/distillation/engine.py)

---

## ✅ 验收标准

### 功能验收
- [ ] 能够自主浏览网页
- [ ] 能够提取网页内容
- [ ] 能够解析知识结构
- [ ] 能够存储到本地数据库
- [ ] 能够蒸馏知识
- [ ] 能够生成技能

### 性能验收
- [ ] 页面访问延迟 < 3 秒
- [ ] 知识检索延迟 < 100ms
- [ ] 技能生成时间 < 10 秒
- [ ] 系统稳定性 > 95%

### 质量验收
- [ ] 单元测试覆盖率 > 80%
- [ ] 代码审查通过
- [ ] 文档完整
- [ ] 实验结果达标

---

**文档版本**: 1.0.0  
**创建日期**: 2026-04-15  
**审批状态**: 待审批
