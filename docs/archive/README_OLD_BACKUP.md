# 燧者（Prome）：自主进化智能体架构方案

An autonomous evolutionary agent architecture designed for self-learning and continuous improvement.

## 项目概述

"燧者（Prome）" 是一个具备自主进化能力的智能体架构，通过三大核心基础模块和三层进化闭环，实现智能体的持续学习和自我提升。该架构摒弃了传统的零散文件管理和文本指导方式，采用结构化的现代数据库和代码级封装，为 AI 提供了一个能够自主思考、行动和学习的完整框架。

## 核心基础模块构建

### 1. 记忆与知识中枢 (Cognitive Memory Center)

- **短期工作记忆 (Context RAM)**：记录当前任务的上下文、环境状态和近期的动作序列（Log）。
- **向量数据库 (Vector DB)**：用于存储"经验"。当 AI 遇到新问题时，通过模糊语义搜索，快速匹配过往相似的成功经验。
- **知识图谱 (Knowledge Graph)**：用于存储"逻辑与常识"。以节点和连线的方式记录世界规律，为跨领域的创新思考提供推理路径。

### 2. 动作技能库 (Skill API Library)

- 底层操作（如机械手的抓握、移动）由 ROS 2 等机器人中间件接管。
- AI 层调用的不再是文本，而是高度封装的 **API/代码基元 (Action Primitives)**。
- 支持动态注册和执行技能，以及从经验中蒸馏新技能。

### 3. 数字孪生沙盒 (Simulation Sandbox)

- 一个与真实世界物理规律一致的虚拟环境，用于无损高频试错。
- AI 所有疯狂的、未经验证的创新想法，都必须先在沙盒中进行验证。
- 支持强化学习和高频试错，加速技能学习和验证过程。

## 运行机制：三大核心进化闭环

### **Step1**：探索与执行（内环：秒级响应）

**核心目标：** 在真实或虚拟环境中完成具体任务，并收集反馈。

1. **环境感知与目标生成**：通过多模态输入获取当前状态，自主生成探索性目标。
2. **动态规划 (ReAct 模式)**：采用"思考一步 -> 执行一步 -> 观察一步"的动态循环。
3. **动作前校验与执行**：评估当前物理参数是否允许执行，执行后比对"预期状态"与"实际反馈"。
4. **日志记录**：自动生成结构化的执行日志，包含前置状态、采取的 API 动作、观测到的结果、成功/失败标记。

### **Step2**：思考与沉淀（中环：分钟级反思）

**核心目标：** 分析探索过程中的成败，更新知识库，产生新假设。

1. **预期差异分析**：当执行失败时，提取日志，计算"为什么现实与我的预测不同？"。
2. **多层级归因**：
   - **低级错误**：参数设置错误？-> 更新当前任务的参数。
   - **经验盲区**：遇到了没见过的情况？-> 搜索向量数据库和知识图谱。
   - **知识瓶颈**：现有数据库无法解释？-> 触发外部搜索补充新知识。
3. **经验提炼与图谱更新**：将成功的执行参数存入向量库；将发现的新规律沉淀为知识图谱的新节点。
4. **创新火花提取**：汇总探索中的奇异现象，进行跨域关联思考，生成新的假设。

### **Step3**：启迪与进化（外环：小时/天级跃迁）

**核心目标：** 验证创新想法，生成新技能，实现系统扩容（即"自主更新"）。

1. **沙盒环境搭建**：针对"思考阶段"提交的假设，自动编写测试代码，在虚拟物理模拟器中搭建测试场景。
2. **强化学习与高频试错**：在模拟器中将时间加速，进行成千上万次的试错运行。
3. **反馈循环**：
   - **失败**：提取失败的 Error Log，退回给"思考模块"重新修改假设和代码。
   - **成功**：记录最优的执行路径和参数。
4. **技能固化与封档 (Skill Distillation)**：将模拟器中跑通的复杂动作序列，打包编译成一个全新的底层 API 接口，并注册到"动作技能库"中。

## 知识图谱集成系统

### 系统特性

PROME 集成了强大的知识图谱系统，提供两大核心功能模块：

#### 1. 因果链分析模块

- **实体管理**: 支持事件、状态、条件、结果四种实体类型
- **关系建模**: 提供导致(CAUSES)、使能(ENABLES)、阻止(PREVENTS)三种因果关系
- **路径分析**: 自动查找实体间的所有因果路径
- **影响评估**: 评估实体的影响范围和强度
- **可视化展示**: 直观的图形化界面

#### 2. 技能依赖图模块

- **技能节点**: 支持多等级、多难度的技能建模
- **依赖关系**: 必需、推荐、可选三种依赖类型
- **前置识别**: 自动识别学习某技能所需的前置技能
- **路径规划**: 智能规划最优学习路径
- **缺口分析**: 分析当前技能与目标技能的差距

### 快速开始

```bash
# 1. 配置Neo4j（编辑.env文件）
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_password

# 2. 运行测试
python scripts/test_knowledge_graph.py

# 3. 启动前端服务
python scripts/run_frontend.py

# 4. 访问知识图谱界面
# http://localhost:5000/knowledge-graph
```

详细文档请参考 [知识图谱文档](docs/modules/knowledge-graph.md)

## 性能优化系统

### 优化成果

PROME实施了全面的性能优化，显著提升了LLM相关应用的运行效率：

- ✅ **LLM响应延迟降低 60-80%**（通过智能缓存）
- ✅ **资源利用率提升 3-5倍**（通过环境池复用）
- ✅ **向量处理吞吐量提升 2-3倍**（通过批量优化）
- ✅ **内存使用优化 40%**（通过智能缓存管理）

### 核心优化模块

#### 1. LLM缓存机制

- **多级缓存**: L1内存缓存 + L2 Redis分布式缓存
- **智能失效**: TTL + LRU双重失效机制
- **缓存键设计**: 基于prompt + model + parameters的SHA256哈希
- **自动降级**: Redis不可用时自动使用内存缓存

#### 2. 环境池复用

- **单例模式**: 全局唯一实例，避免重复初始化
- **自动管理**: 实例创建、复用、销毁自动化
- **生命周期管理**: 空闲超时和最大存活时间控制
- **资源控制**: 最大实例数限制和队列管理

#### 3. 批量向量操作

- **批量API调用**: 一次请求处理多个文本
- **并行处理**: 多线程同时处理多个批次
- **异步任务**: 非阻塞任务提交和状态跟踪
- **结果缓存**: 缓存常用查询结果

### 快速开始

```python
from prome.llm.provider_optimized import get_llm_provider
from prome.llm.environment_pool import get_pool_manager
from prome.llm.batch_processor import get_batch_processor

# 1. 使用优化的LLM Provider（自动缓存）
llm = get_llm_provider()
response = llm.generate("你好，世界", use_cache=True)

# 2. 使用环境池（自动复用）
pool_manager = get_pool_manager()
pool = pool_manager.get_pool("default", max_size=10)
with pool.get_instance() as instance:
    # 使用instance
    pass

# 3. 批量处理向量
processor = get_batch_processor()
results = processor.process_batch_sync(["文本1", "文本2", "文本3"])
```

### 性能测试

```bash
# 运行性能基准测试
python scripts/performance_benchmark.py
```

详细优化报告请参考 [性能优化报告](docs/optimization/performance-report.md)

## 技术栈

- Python 3.9+
- Pydantic V2
- Pydantic Settings
- 大语言模型 API（OpenAI/智谱 AI）
- 向量数据库（Pinecone，可选）
- 图数据库（Neo4j，可选）
- 物理模拟器（如 Isaac Sim 或 MuJoCo，可选）
- 机器人中间件（如 ROS 2，可选）
- D3.js 可视化库

## 项目结构

```
PROME/
 ├── pyproject.toml              # 项目配置文件
 ├── README.md                   # 项目说明文档
 ├── requirements.txt            # 依赖项列表
 ├── .env                        # 环境变量配置
 ├── src/
 │   └── prome/                  # 主包
 │       ├── __init__.py
 │       ├── core/               # 核心层
 │       │   ├── __init__.py
 │       │   ├── schemas.py      # 数据结构定义
 │       │   ├── exceptions.py   # 自定义异常
 │       │   └── config.py       # 环境变量管理
 │       ├── interfaces/         # 接口层
 │       │   ├── __init__.py
 │       │   ├── memory_abc.py   # 记忆管理接口
 │       │   ├── skill_abc.py    # 技能管理接口
 │       │   └── sandbox_abc.py  # 沙盒接口
 │       ├── memory/             # 记忆模块
 │       │   ├── __init__.py
 │       │   ├── context_ram.py  # 短期记忆
 │       │   ├── vector_db.py    # 向量数据库集成
 │       │   ├── graph_db.py     # 图数据库集成
 │       │   └── manager.py      # 记忆管理器实现
 │       ├── skills/             # 技能模块
 │       │   ├── __init__.py
 │       │   ├── registry.py     # 技能注册表实现
 │       │   └── primitives/     # 基础技能集
 │       ├── sandbox/            # 沙盒模块
 │       │   ├── __init__.py
 │       │   ├── simulator.py    # 沙盒模拟器实现
 │       │   └── physics_engine.py # 物理引擎
 │       ├── llm/                # LLM 模块
 │       │   ├── __init__.py
 │       │   ├── provider.py     # LLM 提供商封装
 │       │   └── prompts/        # Prompt 模板库
 │       └── loops/              # 控制循环
 │           ├── __init__.py
 │           ├── inner.py        # Inner Loop 实现
 │           ├── middle.py       # Middle Loop 实现
 │           └── outer.py        # Outer Loop 实现
 ├── tests/                      # 测试目录
 │   ├── test_memory/
 │   ├── test_skills/
 │   └── test_loops/
 └── scripts/                    # 脚本工具
     ├── db_init.py              # 数据库初始化脚本
     ├── run_agent.py            # 主系统启动脚本
     └── run_frontend.py         # 前端面板启动脚本
```

## 安装说明

### 1. 克隆项目

```bash
git clone <repository-url>
cd PROME
```

### 2. 安装依赖

使用 pip：

```bash
pip install -r requirements.txt
```

或使用 Poetry：

```bash
poetry install
```

### 3. 安装额外依赖

如果使用智谱 AI：

```bash
pip install zhipuai
```

如果使用 Pinecone：

```bash
pip install pinecone-client
```

如果使用 Neo4j：

```bash
pip install neo4j
```

## 配置说明

编辑 `.env` 文件，配置相关参数：

### 大语言模型配置

**使用 OpenAI：**

```env
llm_api_key=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
llm_model=gpt-4
```

**使用智谱 AI（国内免费 API）：**

```env
llm_api_key=your_zhiyuan_api_key_here
llm_model=glm-4
```

### 数据库配置（可选）

```env
# Pinecone 配置
pinecone_api_key=your_pinecone_api_key_here
pinecone_environment=your_pinecone_environment_here

# Neo4j 配置
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here
```

## 使用方法

### 启动核心系统

```bash
python scripts/run_agent.py
```

### 启动前端面板

```bash
python scripts/run_frontend.py
```

### 初始化数据库（可选）

```bash
python scripts/db_init.py
```

## 扩展指南

### 添加新技能

在 `src/prome/skills/primitives/` 目录中创建新的技能文件，然后在系统启动时注册：

```python
# 在 run_agent.py 中
from prome.skills.registry import SkillRegistryImpl

skill_registry = SkillRegistryImpl()

# 注册新技能
def custom_skill(param1, param2):
    """Custom skill implementation"""
    return f"Processed {param1} and {param2}"

skill_registry.register_skill("custom_skill", custom_skill)
```

### 添加新的 LLM 提供商

在 `src/prome/llm/provider.py` 中扩展 `_get_provider` 方法：

```python
def _get_provider(self):
    """Get the appropriate LLM provider based on model name"""
    if "gpt" in self.model.lower():
        return self._init_openai()
    elif "glm" in self.model.lower():
        return self._init_zhiyuan()
    elif "ernie" in self.model.lower():
        return self._init_baidu()
    # Add other providers as needed
    raise LLMException(f"Unsupported model: {self.model}")

# 添加相应的初始化方法
def _init_baidu(self):
    """Initialize Baidu Ernie provider"""
    # Implementation here
    pass
```

## 贡献说明

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 联系方式

如有问题或建议，请通过 GitHub Issues 或2667605815\@qq.com联系我们。
