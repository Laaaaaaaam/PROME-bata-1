# 燧者（PROME）：自主进化智能体架构

<div align="center">

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![Code Style](https://img.shields.io/badge/code%20style-pep8-orange.svg)](https://www.python.org/dev/peps/pep-0008/)
[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen.svg)](CHANGELOG.md)

**An Autonomous Evolutionary Agent Architecture for Self-Learning and Continuous Improvement**

[English](#english) | [中文文档](#中文文档)

</div>

---

## 中文文档

### 📖 项目概述

**燧者（PROME）** 是一个具备自主进化能力的智能体架构，通过三大核心基础模块和三层进化闭环，实现智能体的持续学习和自我提升。该架构摒弃了传统的零散文件管理和文本指导方式，采用结构化的现代数据库和代码级封装，为 AI 提供了一个能够自主思考、行动和学习的完整框架。

PROME 由以下子系统协同构成：

| 子系统 | 定位 | 核心能力 |
|--------|------|----------|
| **PROME Core** | 核心引擎 | 三环进化、记忆系统、技能库、沙盒环境、强化学习 |
| **Prome-Claw** | 自进化框架 | CLI 工具、视觉理解、浏览器自动化、任务调度、认证鉴权、配置中心、监控 |
| **PROME Assistant** | 文档问答助手 | 多格式文档检索、RAG 智能问答、增量索引、GUI/API 双模式 |
| **PROME Agent App** | 智能代理应用 | 工作流引擎、状态管理、任务编排、CLI/GUI 双模式 |
| **PROME Frontend** | Web 前端 | 聊天界面、知识图谱可视化、因果链分析、技能依赖图 |

#### 核心价值主张

- **🧠 自主进化**：通过三环闭环机制实现持续学习和自我优化
- **🔄 智能反思**：从失败中学习，从成功中提炼经验
- **🚀 技能蒸馏**：自动生成和优化新技能
- **📊 知识积累**：构建结构化的知识图谱和经验库
- **👁️ 视觉理解**：集成视觉模型，实现截图-识别-推理-执行的闭环控制
- **🤖 智能自动化**：浏览器自动化、桌面操作、智能任务执行

---

### 🌟 核心特性

#### 1. 三环进化机制

```
┌─────────────────────────────────────────────────────────────┐
│                    PROME 三环架构                            │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│    ┌──────────────┐      ┌──────────────┐      ┌──────────┐│
│    │  Inner Loop  │ ──── │ Middle Loop  │ ──── │Outer Loop││
│    │  (秒级响应)   │      │ (分钟级反思)  │      │(小时级跃迁)││
│    │  探索与执行   │      │  思考与沉淀   │      │启迪与进化 ││
│    └──────────────┘      └──────────────┘      └──────────┘│
│           │                     │                      │    │
│           ▼                     ▼                      ▼    │
│    ┌──────────────┐      ┌──────────────┐      ┌──────────┐│
│    │  模拟器环境   │      │  向量数据库   │      │技能注册表││
│    │  (沙盒试错)   │      │  (错误检索)   │      │(自我写入)││
│    └──────────────┘      └──────────────┘      └──────────┘│
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

| 循环              | 时间尺度    | 核心功能           | 关键技术              |
| --------------- | ------- | -------------- | ----------------- |
| **Inner Loop**  | 秒级响应    | 环境感知、动态规划、动作执行 | ReAct模式、LangChain |
| **Middle Loop** | 分钟级反思   | 失败分析、经验提炼、假设生成 | 向量检索、错误归因         |
| **Outer Loop**  | 小时/天级跃迁 | 沙盒验证、技能蒸馏、系统扩容 | 强化学习、代码生成         |

#### 2. 核心基础模块

##### 记忆与知识中枢

- **Context RAM（短期工作记忆）**：记录当前任务的上下文、环境状态和近期的动作序列，访问延迟 <10ms
- **Vector DB（向量数据库）**：存储历史经验，支持语义相似性检索，访问延迟 <100ms
- **Knowledge Graph（知识图谱）**：存储结构化知识和因果关系，支持逻辑推理，访问延迟 <500ms

##### 动作技能库

- **Primitives（基础技能集）**：提供5个模拟动作函数（抓取、分析、存储、移动、观察）
- **Self-Writer（技能自我写入）**：自动代码生成、安全检查机制、动态技能注册
- **Evaluator（技能评估器）**：多维度评估、等级判定、注册建议

##### 数字孪生沙盒

- **Environment（环境模拟）**：支持5种任务类型（排序、导航、组装、数据处理、物体操作）
- **Simulator（物理引擎）**：与真实世界物理规律一致的虚拟环境
- **RL Module（强化学习）**：支持高频试错和策略优化

#### 3. Prome-Claw 扩展能力

- **视觉理解**：集成 glm-4v-flash 视觉模型，实现截图-识别-推理-执行闭环
- **智能自动化**：三层自动化架构（智能视觉反馈 / 慢速演示 / 基础自动化）
- **任务调度**：优先级队列、熔断器、限流器、重试机制
- **认证鉴权**：API Key / OAuth2 / JWT 三种认证方式
- **配置中心**：Env / Consul / Etcd 多后端配置管理
- **可观测性**：Prometheus / 文件日志 / Noop 三种监控后端
- **LLM 代理**：Failover 故障转移、两级缓存、健康检查

#### 4. 性能优化成果

- ✅ **LLM响应延迟降低 60-80%**（通过智能缓存）
- ✅ **资源利用率提升 3-5倍**（通过环境池复用）
- ✅ **向量处理吞吐量提升 2-3倍**（通过批量优化）
- ✅ **内存使用优化 40%**（通过智能缓存管理）

---

### 🏗️ 系统架构

```
PROME/
├── src/prome/                  # 主包
│   ├── core/                   # 核心层
│   │   ├── schemas.py          # 数据结构定义
│   │   ├── async_schemas.py    # 异步数据结构
│   │   ├── exceptions.py       # 自定义异常
│   │   ├── config.py           # 环境变量管理
│   │   ├── logger.py           # 日志模块
│   │   ├── async_orchestrator.py # 异步编排器
│   │   ├── performance_monitor.py # 性能监控
│   │   ├── resource_pool.py    # 资源池
│   │   └── task_queue.py       # 任务队列
│   ├── interfaces/             # 接口层
│   │   ├── memory_abc.py       # 记忆管理接口
│   │   ├── skill_abc.py        # 技能管理接口
│   │   └── sandbox_abc.py      # 沙盒接口
│   ├── memory/                 # 记忆模块
│   │   ├── context_ram.py      # 短期记忆
│   │   ├── vector_db.py        # 向量数据库基类
│   │   ├── json_vector_db.py   # JSON向量数据库
│   │   ├── chroma_vector_db.py # ChromaDB向量数据库
│   │   ├── graph_db.py         # 图数据库
│   │   ├── causal_chain.py     # 因果链分析
│   │   ├── skill_dependency.py # 技能依赖图
│   │   └── manager.py          # 记忆管理器
│   ├── skills/                 # 技能模块
│   │   ├── registry.py         # 技能注册表
│   │   ├── self_writer.py      # 技能自我写入
│   │   ├── evaluator.py        # 技能评估器
│   │   └── primitives/         # 基础技能集
│   ├── sandbox/                # 沙盒模块
│   │   ├── environment.py      # 环境模拟
│   │   ├── simulator.py        # 沙盒模拟器
│   │   └── physics_engine.py   # 物理引擎
│   ├── llm/                    # LLM 模块
│   │   ├── provider.py         # LLM 提供商
│   │   ├── provider_optimized.py # 优化的LLM提供商
│   │   ├── cache.py            # 缓存机制
│   │   ├── distributed_cache.py # 分布式缓存
│   │   ├── environment_pool.py # 环境池
│   │   ├── batch_processor.py  # 批量处理器
│   │   └── quantized_embedding.py # 量化嵌入
│   ├── rl/                     # 强化学习模块
│   │   ├── action_strategies.py # 动作选择策略
│   │   ├── hypothesis_learner.py # 假设优先级学习
│   │   ├── environment.py      # RL环境
│   │   ├── integration.py      # 集成模块
│   │   └── visualization.py    # 可视化工具
│   ├── loops/                  # 控制循环
│   │   ├── inner.py            # Inner Loop
│   │   ├── middle.py           # Middle Loop
│   │   ├── enhanced_middle_loop.py # 增强版Middle Loop
│   │   ├── outer.py            # Outer Loop
│   │   ├── orchestrator.py     # 三环编排器
│   │   └── langchain_react_agent.py # LangChain ReAct智能体
│   ├── database/               # 数据库层
│   │   ├── chromadb_pool.py    # ChromaDB连接池
│   │   ├── connection_pool.py  # 通用连接池
│   │   └── neo4j_pool.py       # Neo4j连接池
│   └── agent_app/              # 智能代理应用
│       ├── core/               # 核心层（配置、状态、工作流）
│       ├── cli/                # CLI界面
│       ├── gui/                # GUI界面
│       ├── input/              # 输入解析与验证
│       ├── control/            # 执行控制与检查点
│       ├── reasoning/          # 推理与规划
│       ├── vision/             # 屏幕分析与捕获
│       ├── monitor/            # 状态追踪与进度
│       └── feedback/           # 可视化与展示
├── prome-claw/                 # Prome-Claw 自进化框架
│   ├── core/                   # 核心引擎（IEngine、状态机）
│   ├── cli/                    # CLI 工具（Typer）
│   ├── scheduler/              # 任务调度（优先级/熔断/限流）
│   ├── downloader/             # LLM 代理（Failover/缓存）
│   ├── parser/                 # 技能插件（注册/安全检查）
│   ├── monitor/                # 监控指标（Prometheus/文件日志）
│   ├── memory/                 # 记忆系统（RAM/Vector/Graph）
│   ├── rl/                     # 强化学习（4种策略）
│   ├── sandbox/                # 沙盒环境（仿真验证）
│   ├── vision/                 # 视觉识别（屏幕/摄像头）
│   ├── automation/             # 自动化控制（鼠标/键盘/浏览器）
│   ├── auth/                   # 认证适配（API Key/OAuth2/JWT）
│   ├── config/                 # 配置中心（Env/Consul/Etcd）
│   ├── prome.config.yaml       # 配置模板
│   └── docs/                   # 架构/API/运维文档
├── prome_claw/                 # Prome-Claw 安装包
│   ├── cli/                    # CLI 入口
│   ├── auth/                   # 认证模块
│   ├── config/                 # 配置模块
│   ├── downloader/             # 下载代理
│   ├── monitor/                # 监控模块
│   ├── parser/                 # 插件管理
│   ├── rl/                     # 强化学习
│   └── scheduler/              # 调度器
├── docs/assistant/             # AI文档问答助手
│   ├── core/                   # 核心模块（文档处理/向量存储/问答引擎）
│   ├── api/                    # RESTful API
│   ├── ui/                     # GUI 界面
│   ├── utils/                  # 工具模块
│   └── tests/                  # 测试模块
├── frontend/                   # Web 前端
│   ├── app.py                  # Flask 应用
│   ├── async_dashboard.py      # 异步面板
│   ├── prome_gui.py            # PROME GUI
│   ├── templates/              # HTML 模板
│   └── static/                 # 静态资源（JS/CSS）
├── scripts/                    # 脚本工具
│   ├── db_init.py              # 数据库初始化
│   ├── run_agent.py            # 主系统启动
│   ├── run_frontend.py         # 前端启动
│   └── performance_benchmark.py # 性能基准测试
├── tests/                      # 测试套件
│   ├── integration/            # 集成测试
│   ├── k6/                     # 性能测试（k6）
│   └── benchmark_sandbox.py    # 沙盒基准测试
├── data/                       # 数据目录
│   ├── chroma_db/              # ChromaDB数据
│   └── vector_db.json          # JSON向量数据库
├── docs/                       # 文档目录
│   ├── architecture/           # 架构文档
│   ├── modules/                # 模块文档
│   ├── guides/                 # 使用指南
│   ├── development/            # 开发文档
│   ├── optimization/           # 优化文档
│   ├── experiments/            # 实验报告
│   ├── claw/                   # Claw 设计文档
│   └── archive/                # 历史归档
├── pyproject.toml              # 项目配置
├── requirements.txt            # 依赖项列表
└── .env                        # 环境变量配置
```

---

### 🔧 技术栈

| 类别 | 技术 | 版本 | 说明 |
|------|------|------|------|
| **核心语言** | Python | 3.9+ | 主开发语言 |
| **数据验证** | Pydantic | V2 | 数据结构定义与自动验证 |
| **配置管理** | Pydantic Settings | V2 | 环境变量管理 |
| **LLM 集成** | OpenAI / 智谱 AI | - | 大语言模型接口 |
| **向量数据库** | ChromaDB / Pinecone | 0.4+ | 经验存储与检索 |
| **图数据库** | Neo4j | 5.0+ | 知识图谱存储 |
| **缓存** | Redis | 4.0+ | 分布式二级缓存 |
| **Web 框架** | Flask | 3.0+ | 前端面板与 API 服务 |
| **CLI 工具** | Typer | 0.9+ | 命令行界面 |
| **终端美化** | Rich | 13.0+ | 终端输出格式化 |
| **LangChain** | LangChain | 0.1+ | ReAct 智能体框架 |
| **嵌入模型** | Sentence-Transformers | 2.2+ | 文本向量化 |
| **监控** | Prometheus | - | 指标采集与告警 |
| **配置中心** | Consul / Etcd | - | 分布式配置管理 |
| **异步** | asyncio | 内置 | 原生异步支持 |

---

### 🚀 快速开始

#### 环境要求

| 项目 | 最低要求 | 推荐配置 |
|------|----------|----------|
| **Python** | 3.9+ | 3.11+ |
| **内存** | 4GB | 8GB+ |
| **存储** | 5GB | 10GB+ |
| **操作系统** | Windows 10 / macOS 10.15 / Ubuntu 18.04 | Windows 11 / macOS 13 / Ubuntu 22.04 |

#### 安装步骤

##### 1. 克隆项目

```bash
git clone <repository-url>
cd PROME
```

##### 2. 创建虚拟环境

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

##### 3. 安装依赖

使用 pip：

```bash
pip install -r requirements.txt
```

或使用 Poetry：

```bash
poetry install
```

##### 4. 安装 Prome-Claw（可选）

```bash
pip install -e ./prome-claw
```

##### 5. 安装额外依赖

```bash
# 智谱 AI 支持
pip install zhipuai

# Pinecone 向量数据库
pip install pinecone-client

# Neo4j 图数据库
pip install neo4j

# Redis 缓存
pip install redis
```

##### 6. 配置环境变量

编辑 `.env` 文件，配置相关参数：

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

**数据库配置（可选）：**

```env
# Pinecone 配置
pinecone_api_key=your_pinecone_api_key_here
pinecone_environment=your_pinecone_environment_here

# Neo4j 配置
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here

# Redis 配置
redis_host=localhost
redis_port=6379
redis_password=your_password
```

##### 7. 验证安装

```bash
# 检查核心依赖
python -c "import pydantic; print(f'Pydantic: {pydantic.__version__}')"

# 检查 Prome-Claw CLI
prome-claw doctor

# 运行测试
pytest
```

---

### 📚 使用方法

#### 启动核心系统

```bash
python scripts/run_agent.py
```

#### 启动前端面板

```bash
python scripts/run_frontend.py
```

访问 `http://localhost:5000` 查看前端面板，提供聊天界面、知识图谱可视化、因果链分析和技能依赖图等功能。

#### 启动 AI 文档问答助手

```bash
# GUI 模式
python docs/assistant/main.py gui

# API 服务模式
python docs/assistant/main.py api --host 127.0.0.1 --port 8765
```

#### 使用 Prome-Claw CLI

```bash
# 初始化配置
prome-claw init

# 健康检查
prome-claw doctor

# 启动服务
prome-claw server start

# 视觉识别
prome-claw vision capture

# 浏览器自动化
prome-claw browser run

# 智能自动化
prome-claw intelligent run --task "打开B站并搜索Python教程"
```

#### 使用 Agent App

```bash
# GUI 模式（默认）
python -m prome.agent_app

# CLI 模式
python -m prome.agent_app --cli

# 直接执行任务
python -m prome.agent_app --task "打开浏览器"
```

#### 初始化数据库（可选）

```bash
python scripts/db_init.py
```

#### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定模块测试
python scripts/test_inner_loop.py
python scripts/test_middle_loop.py
python scripts/test_outer_loop.py
python scripts/test_rl_module.py
python scripts/test_knowledge_graph.py

# 运行带覆盖率的测试
pytest --cov=src/prome
```

#### 性能基准测试

```bash
python scripts/performance_benchmark.py
```

---

### ⚙️ 配置说明

#### 大语言模型配置

| 配置项 | 描述 | 默认值 | 示例 |
|--------|------|--------|------|
| `llm_api_key` | LLM API 密钥 | - | `sk-xxxx...` |
| `llm_model` | LLM 模型名称 | `glm-4` | `gpt-4`, `glm-4`, `glm-4-flash` |
| `llm_temperature` | 生成温度 | `0.7` | `0.0` - `1.0` |
| `llm_max_tokens` | 最大生成 token 数 | `2000` | `1000`, `4000` |

#### 数据库配置

| 配置项 | 描述 | 默认值 |
|--------|------|--------|
| `pinecone_api_key` | Pinecone API 密钥 | - |
| `pinecone_environment` | Pinecone 环境 | - |
| `neo4j_uri` | Neo4j 连接 URI | `bolt://localhost:7687` |
| `neo4j_username` | Neo4j 用户名 | `neo4j` |
| `neo4j_password` | Neo4j 密码 | - |
| `redis_host` | Redis 主机 | `localhost` |
| `redis_port` | Redis 端口 | `6379` |

#### 缓存配置

| 配置项 | 描述 | 默认值 |
|--------|------|--------|
| `cache_l1_size` | L1缓存大小 | `1000` |
| `cache_l1_ttl` | L1缓存TTL（秒） | `1800` |
| `cache_l2_ttl` | L2缓存TTL（秒） | `3600` |

#### 环境池配置

| 配置项 | 描述 | 默认值 |
|--------|------|--------|
| `pool_max_size` | 池最大实例数 | `10` |
| `pool_idle_timeout` | 空闲超时（秒） | `1800` |
| `pool_max_age` | 最大存活时间（秒） | `7200` |

#### 三环配置

| 配置项 | 描述 | 默认值 |
|--------|------|--------|
| `inner_loop_max_iterations` | Inner Loop 最大迭代次数 | `10` |
| `inner_loop_timeout` | Inner Loop 超时时间（秒） | `60` |
| `middle_loop_similarity_threshold` | Middle Loop 相似度阈值 | `0.7` |
| `middle_loop_max_hypotheses` | Middle Loop 最大假设数量 | `10` |
| `outer_loop_success_threshold` | Outer Loop 成功阈值 | `0.7` |
| `outer_loop_max_sim_trials` | Outer Loop 最大模拟试验次数 | `3` |

> 💡 完整配置说明请参考 [配置指南](docs/guides/configuration.md) 和 [prome-claw/prome.config.yaml](prome-claw/prome.config.yaml)

---

### 📖 文档导航

#### 架构设计

- [架构概述](docs/architecture/overview.md) - 系统整体架构设计
- [三环系统详解](docs/architecture/three-loop-system.md) - Inner/Middle/Outer Loop 详细说明
- [Prome-Claw 架构](prome-claw/docs/ARCHITECTURE.md) - Prome-Claw 框架架构设计

#### 核心模块

- [Inner Loop 模块](docs/modules/inner-loop.md) - 感知与执行循环
- [Middle Loop 模块](docs/modules/middle-loop.md) - 反思与学习循环
- [Outer Loop 模块](docs/modules/outer-loop.md) - 进化与优化循环
- [记忆系统](docs/modules/memory-system.md) - Context RAM、Vector DB、Knowledge Graph
- [技能库](docs/modules/skill-library.md) - 技能注册、自我写入、评估
- [沙盒环境](docs/modules/sandbox.md) - 模拟器与物理引擎
- [强化学习模块](docs/modules/rl-module.md) - 动作选择与假设学习
- [知识图谱](docs/modules/knowledge-graph.md) - 因果链分析与技能依赖图

#### 用户指南

- [安装指南](docs/guides/installation.md) - 详细安装步骤
- [配置指南](docs/guides/configuration.md) - 配置参数说明
- [操作手册](docs/guides/operation-manual.md) - 完整操作指南
- [故障排除](docs/guides/troubleshooting.md) - 常见问题解答

#### 开发文档

- [API 参考](docs/development/api-reference.md) - API 接口文档
- [扩展指南](docs/development/extension-guide.md) - 如何扩展系统
- [测试指南](docs/development/testing-guide.md) - 测试方法说明
- [Prome-Claw API](prome-claw/docs/API.md) - Prome-Claw API 文档
- [Prome-Claw 运维手册](prome-claw/docs/OPERATION.md) - 运维操作指南

#### 性能优化

- [性能优化报告](docs/optimization/performance-report.md) - 优化成果展示
- [优化指南](docs/optimization/optimization-guide.md) - 优化方法说明
- [优化目录](docs/optimization/optimization-catalog.md) - 优化项目清单

#### 实验报告

- [强化学习实验](docs/experiments/rl-experiments.md) - RL模块实验结果

#### 子系统文档

- [AI文档问答助手](docs/assistant/README.md) - 文档检索与问答系统
- [Prome-Claw 快速开始](prome-claw/QUICK_START.md) - 浏览器自动化快速入门
- [智能自动化指南](prome-claw/INTELLIGENT_AUTOMATION_GUIDE.md) - 视觉反馈自动化
- [视觉验证报告](prome-claw/VISION_VALIDATION_REPORT.md) - VISION 功能验证
- [浏览器自动化说明](prome-claw/README_BROWSER.md) - 浏览器操作使用说明

---

### 🔧 扩展指南

#### 添加新技能

在 `src/prome/skills/primitives/` 目录中创建新的技能文件，然后在系统启动时注册：

```python
from prome.skills.registry import SkillRegistryImpl

skill_registry = SkillRegistryImpl()

def custom_skill(param1, param2):
    """Custom skill implementation"""
    return f"Processed {param1} and {param2}"

skill_registry.register_skill("custom_skill", custom_skill)
```

#### 添加新的 LLM 提供商

在 `src/prome/llm/provider.py` 中扩展 `_get_provider` 方法：

```python
def _get_provider(self):
    if "gpt" in self.model.lower():
        return self._init_openai()
    elif "glm" in self.model.lower():
        return self._init_zhiyuan()
    raise LLMException(f"Unsupported model: {self.model}")
```

#### 添加新的任务类型

在 `src/prome/sandbox/environment.py` 中扩展 `TaskType` 枚举：

```python
class TaskType(Enum):
    SORTING = "sorting"
    NAVIGATION = "navigation"
    ASSEMBLY = "assembly"
    DATA_PROCESSING = "data_processing"
    OBJECT_MANIPULATION = "object_manipulation"
    CUSTOM = "custom"
```

---

### 📊 性能指标

| 指标 | 优化前 | 优化后 | 提升幅度 |
|------|--------|--------|----------|
| **LLM响应延迟** | 1-3秒 | <0.5秒（缓存命中） | 60-80% ↓ |
| **环境初始化** | 100-200ms | <10ms（池复用） | 90-95% ↓ |
| **向量吞吐量** | 10 texts/s | 30+ texts/s | 200% ↑ |
| **API调用成本** | 高 | 降低60-80% | 60-80% ↓ |
| **资源利用率** | 低 | 高 | 3-5倍 ↑ |
| **内存使用** | 高 | 优化40% | 40% ↓ |

---

### ❓ 常见问题解答

#### 安装相关

**Q: Python 版本不兼容怎么办？**

```bash
# 使用 pyenv 安装 Python 3.9+
pyenv install 3.9.0
pyenv local 3.9.0
```

**Q: 依赖安装失败？**

```bash
# 升级 pip 并清除缓存重新安装
python -m pip install --upgrade pip
pip cache purge
pip install -r requirements.txt --no-cache-dir

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**Q: Windows 下虚拟环境激活失败？**

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\activate
```

#### 配置相关

**Q: 提示"未配置 llm_api_key"？**

1. 检查 `.env` 文件是否存在于项目根目录
2. 确认 API Key 格式正确，无多余空格或引号
3. 确认 `llm_model` 与 API Key 对应的提供商匹配

**Q: 数据库连接失败？**

```bash
# 检查 Neo4j 状态
neo4j status

# 检查 Redis 状态
redis-cli ping
```

#### 运行相关

**Q: LLM 调用超时？**

1. 检查网络连接是否稳定
2. 验证 API Key 有效性
3. 检查 API 配额是否充足

**Q: 内存不足？**

```python
from prome.llm.cache import LLMCache
cache = LLMCache()
cache.clear()

# 或在 .env 中减小缓存大小
# cache_l1_size=500
```

**Q: Prome-Claw 命令找不到？**

确保已安装 prome-claw 包：`pip install -e ./prome-claw`，并切换到正确目录执行。

> 💡 更多问题请参考 [故障排除指南](docs/guides/troubleshooting.md)

---

### 🛡️ 安全性

#### 已实施的安全措施

- ✅ AST静态分析阻止危险模块导入
- ✅ 受限`__builtins__`环境执行
- ✅ 代码长度限制（5000字符）
- ✅ 执行超时控制（5秒）
- ✅ 模块白名单机制（仅允许 math/random/time 等安全模块）
- ✅ 危险模式黑名单（禁止 `__import__`/`eval`/`exec`/`os.`/`subprocess.` 等）
- ✅ 多种认证方式（API Key / OAuth2 / JWT）

#### 安全最佳实践

- 不要硬编码 API 密钥
- 定期轮换密钥
- 使用环境变量管理敏感信息
- 在生产环境中配置访问控制
- 启用 HTTPS 传输

---

### 🤝 贡献指南

我们欢迎所有形式的贡献！请查看 [贡献指南](CONTRIBUTING.md) 了解详细信息。

#### 贡献流程

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

#### 代码规范

- 遵循 PEP 8 代码风格
- 添加类型提示
- 编写单元测试
- 更新相关文档
- 提交消息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范

---

---

### 📞 联系方式

如有问题或建议，请通过以下方式联系：

- **GitHub Issues**: 提交问题和建议
- **邮箱**: 2667605815@qq.com

---

### 🙏 致谢

感谢所有为 PROME 项目做出贡献的开发者和研究人员。

---

## English

### 📖 Project Overview

**PROME (燧者)** is an autonomous evolutionary agent architecture that achieves continuous learning and self-improvement through three core foundation modules and three evolutionary loops. This architecture abandons traditional scattered file management and text guidance, adopting structured modern databases and code-level encapsulation to provide AI with a complete framework for autonomous thinking, action, and learning.

PROME consists of the following cooperating subsystems:

| Subsystem | Role | Core Capabilities |
|-----------|------|-------------------|
| **PROME Core** | Core Engine | Three-loop evolution, memory system, skill library, sandbox, RL |
| **Prome-Claw** | Self-Evolution Framework | CLI, vision, browser automation, scheduling, auth, config center, monitoring |
| **PROME Assistant** | Document Q&A | Multi-format retrieval, RAG Q&A, incremental indexing, GUI/API |
| **PROME Agent App** | Agent Application | Workflow engine, state management, task orchestration, CLI/GUI |
| **PROME Frontend** | Web Frontend | Chat UI, knowledge graph visualization, causal chain, skill dependency |

### 🌟 Core Features

- **🧠 Autonomous Evolution**: Continuous learning and self-optimization through three-loop mechanism
- **🔄 Intelligent Reflection**: Learning from failures, extracting experience from successes
- **🚀 Skill Distillation**: Automatic generation and optimization of new skills
- **📊 Knowledge Accumulation**: Building structured knowledge graphs and experience repositories
- **👁️ Visual Understanding**: Integrated vision model for screenshot-recognition-reasoning-execution loop
- **🤖 Intelligent Automation**: Browser automation, desktop control, smart task execution

### 🚀 Quick Start

#### Installation

```bash
# Clone the repository
git clone <repository-url>
cd PROME

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Install Prome-Claw (optional)
pip install -e ./prome-claw

# Configure environment variables
# Edit .env file with your API keys
```

#### Usage

```bash
# Start the core system
python scripts/run_agent.py

# Start the frontend panel
python scripts/run_frontend.py

# Start the document Q&A assistant
python docs/assistant/main.py gui

# Use Prome-Claw CLI
prome-claw init
prome-claw doctor
prome-claw intelligent run --task "Open browser and search for Python tutorials"

# Run tests
pytest
```

### 📚 Documentation

For detailed documentation, please refer to the [docs](docs/) directory or the Chinese documentation above.

### 🤝 Contributing

We welcome all forms of contributions! Please check [CONTRIBUTING.md](CONTRIBUTING.md) for details.

---

<div align="center">

**Made with ❤️ by PROME Team**

</div>
