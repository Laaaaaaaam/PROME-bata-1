# 核心功能模块

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 模块总览

```
prome-claw/
├── core/           # 核心引擎
├── scheduler/      # 任务调度
├── downloader/     # LLM 代理
├── parser/         # 技能插件
├── monitor/        # 监控指标
├── memory/         # 记忆系统
├── rl/             # 强化学习
├── sandbox/        # 沙盒环境
├── vision/         # 视觉识别
├── automation/     # 自动化控制
├── auth/           # 认证适配
├── config/         # 配置中心
└── cli/            # 命令行工具
```

---

## 1. 核心引擎 (core)

### 1.1 模块职责

核心引擎是 PromeClaw 的心脏，负责三环编排和任务生命周期管理。

### 1.2 核心类

#### IEngine 接口

**文件路径**: `prome-claw/core/engine.py`

```python
class IEngine(ABC):
    @abstractmethod
    async def start(self, config: EngineConfig) -> None:
        """启动引擎"""
        ...
    
    @abstractmethod
    async def stop(self) -> None:
        """停止引擎"""
        ...
    
    @abstractmethod
    async def submit(self, task: TaskInput) -> UUID:
        """提交任务"""
        ...
    
    @abstractmethod
    async def run_inner_loop(self, task: TaskInput) -> TaskOutput:
        """执行 Inner Loop"""
        ...
    
    @abstractmethod
    async def run_middle_loop(self, error_log: Dict) -> TaskOutput:
        """执行 Middle Loop"""
        ...
    
    @abstractmethod
    async def run_outer_loop(self, hypotheses: List[Dict]) -> TaskOutput:
        """执行 Outer Loop"""
        ...
```

#### EngineImpl 实现

**文件路径**: `prome-claw/core/engine.py`

```python
class EngineImpl(IEngine):
    def __init__(
        self,
        scheduler: Any,
        proxy_manager: Any,
        plugin_manager: Any,
        metrics: Any,
        config: EngineConfig,
    ):
        self._scheduler = scheduler
        self._proxy_manager = proxy_manager
        self._plugin_manager = plugin_manager
        self._metrics = metrics
        self._state_machine = EngineStateMachine()
        self._semaphore = asyncio.Semaphore(config.max_concurrent_tasks)
```

### 1.3 状态机

```
IDLE ──start()──> RUNNING ──stop()──> STOPPED
  │                  │                    │
  └─────error───────>┴─────error────────> ERROR
```

**文件路径**: `prome-claw/core/state_machine.py`

---

## 2. 任务调度 (scheduler)

### 2.1 模块职责

负责任务队列管理、并发控制、熔断和限流。

### 2.2 核心功能

| 功能 | 描述 | 配置参数 |
|------|------|----------|
| 优先级调度 | FIFO / PRIORITY / ROUND_ROBIN | `scheduler.policy` |
| 并发控制 | Semaphore 限制并发数 | `scheduler.max_concurrent` |
| 熔断器 | 三态转换 (closed→open→half-open) | `scheduler.circuit_breaker` |
| 限流 | Token Bucket 算法 | `scheduler.rate_limit` |
| 重试 | 指数退避重试 | `scheduler.max_retries` |

### 2.3 熔断器状态转换

```
          失败次数 ≥ threshold
  CLOSED ───────────────────────> OPEN
    ↑                                │
    │          经过 reset_seconds    │
    │          <─────────────────────┤
    │          half-open 状态        │
    │                                │
    └──────── 下次调用成功 ──────────┘
```

---

## 3. LLM 代理 (downloader)

### 3.1 模块职责

统一管理多个 LLM Provider，支持 Failover、缓存和健康检查。

### 3.2 核心类

**文件路径**: `prome-claw/downloader/proxy_manager.py`

```python
class ProxyManagerImpl(IProxyManager):
    async def generate(self, prompt: str, **kwargs) -> str:
        # 1. 检查缓存
        cached = await self.cache.get(prompt)
        if cached:
            return cached
        
        # 2. 选择 Provider
        profile = self._select_profile()
        
        # 3. 调用 LLM
        result = await self._call_llm(profile, prompt, **kwargs)
        
        # 4. 缓存结果
        await self.cache.set(prompt, result)
        return result
```

### 3.3 Provider Profile 配置

**文件路径**: `prome-claw/prome.config.yaml`

```yaml
llm:
  profiles:
    - provider: zhipu
      model: glm-4-flash
      auth_method: api_key
      api_key: ${ZHIPU_API_KEY}
      priority: 0
    - provider: zhipu
      model: glm-4.7-flash
      auth_method: api_key
      api_key: ${ZHIPU_API_KEY}
      priority: 1
  failover_enabled: true
  cache:
    enabled: true
    l1_maxsize: 1000
    l1_ttl_seconds: 1800
```

---

## 4. 技能插件 (parser)

### 4.1 模块职责

管理技能的注册、安全检查、评估和动态生成。

### 4.2 技能分级

| 层级 | 名称 | 描述 |
|------|------|------|
| BUILT_IN | 内置技能 | 系统预定义的 5 个 mock 动作 |
| MANAGED | 受管技能 | 外部注册的技能 |
| DYNAMIC | 动态技能 | Self-Writer 自动生成的技能 |

### 4.3 安全检查

**文件路径**: `prome-claw/prome.config.yaml`

```yaml
skills:
  max_code_length: 5000
  execution_timeout_seconds: 5
  allowed_modules:
    - math
    - random
    - time
    - datetime
    - json
    - re
    - collections
  forbidden_patterns:
    - __import__
    - "eval("
    - "exec("
    - "compile("
    - "open("
    - "os."
    - "sys."
    - "subprocess."
  registration_threshold: 0.7
```

---

## 5. 监控指标 (monitor)

### 5.1 模块职责

提供统一的监控指标接口，支持 Prometheus / Noop / FileLog 三种后端。

### 5.2 核心指标

| 指标名称 | 类型 | 描述 |
|----------|------|------|
| `prome_loop_duration_seconds` | Histogram | 三环各阶段耗时 |
| `prome_llm_call_total` | Counter | LLM 调用计数 |
| `prome_llm_cache_hit_ratio` | Gauge | 缓存命中率 |
| `prome_memory_access_latency_seconds` | Histogram | 记忆层访问延迟 |
| `prome_skill_execution_total` | Counter | 技能执行计数 |
| `prome_skill_evaluation_score` | Gauge | 技能评估分数 |
| `prome_rl_training_reward` | Gauge | RL 训练奖励 |
| `prome_error_total` | Counter | 错误计数（按类型分类） |

### 5.3 后端配置

```yaml
monitor:
  backend: prometheus  # noop | prometheus | file_log
  prometheus:
    port: 9090
```

---

## 6. 记忆系统 (memory)

### 6.1 模块职责

三层记忆系统，支持短期工作记忆、经验向量存储和知识图谱。

### 6.2 三层架构

```
┌─────────────────────────────────────────────────────┐
│                   MemoryManager                      │
├─────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │ Context RAM │  │  Vector DB  │  │ Knowledge   │ │
│  │  (短期记忆)  │  │  (经验存储)  │  │ Graph (知识) │ │
│  │  < 10ms     │  │  < 100ms    │  │  < 500ms    │ │
│  └─────────────┘  └─────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────┘
```

### 6.3 核心类

**文件路径**: `prome-claw/memory/manager.py`

```python
class MemoryManager:
    def __init__(self, ...):
        self.context_ram = ContextRAM(...)
        self.vector_db = ChromaVectorDB(...)
        self.graph_db = KnowledgeGraph(...)
    
    async def store_experience(self, log: ExecutionLog, exp_type: str) -> None:
        """存储经验到三层记忆"""
        self.context_ram.add_execution_log(log)
        self.vector_db.store_success_case(log)  # 或 store_error_case
        self.graph_db.store_execution_log(log)
    
    async def retrieve_relevant_context(self, query: str, top_k: int) -> Dict:
        """并行检索三层记忆"""
        return {
            "ram": self.context_ram.get_recent_logs(top_k),
            "vector": self.vector_db.retrieve_similar_errors(query, None, top_k),
            "graph": self.graph_db.retrieve_related(...),
        }
```

---

## 7. 强化学习 (rl)

### 7.1 模块职责

提供 4 种经典动作选择策略，支持假设优先级学习。

### 7.2 策略对比

| 策略 | 探索方式 | 适用场景 | 参数 |
|------|----------|----------|------|
| Greedy | 无探索 | 已知最优 | 无 |
| ε-Greedy | 随机探索 | 通用场景 | epsilon, epsilon_decay |
| UCB | 不确定性探索 | 稀疏奖励 | c, c_decay |
| Thompson Sampling | 贝叶斯探索 | 不确定环境 | prior_alpha, prior_beta |

### 7.3 核心类

**文件路径**: `prome-claw/rl/strategies.py`

```python
class EpsilonGreedyStrategy(ActionStrategy):
    def select_action(self, state, actions, q_values) -> str:
        if np.random.random() < self.epsilon:
            return np.random.choice(actions)  # 探索
        else:
            return max(actions, key=lambda a: q_values.get(a, 0))  # 利用
    
    def update(self, action: str, reward: float) -> None:
        # 更新 Q 值和 epsilon
        ...
```

---

## 8. 沙盒环境 (sandbox)

### 8.1 模块职责

提供隔离的仿真环境，用于验证假设和 RL 训练。

### 8.2 支持的任务类型

| 任务类型 | 描述 |
|----------|------|
| SORTING | 排序任务 |
| NAVIGATION | 导航任务 |
| ASSEMBLY | 组装任务 |
| DATA_PROCESSING | 数据处理 |
| OBJECT_MANIPULATION | 物体操作 |

### 8.3 环境池

**文件路径**: `prome-claw/sandbox/pool.py`

```python
class EnvironmentPool:
    def __init__(self, max_size: int, task_types: List[TaskType]):
        self.pools: Dict[TaskType, Queue] = {t: Queue() for t in task_types}
    
    async def acquire(self, task_type: TaskType) -> SimulationEnvironment:
        """从池中获取或创建环境"""
        ...
    
    async def release(self, env: SimulationEnvironment) -> None:
        """重置并放回池中"""
        ...
```

---

## 9. 视觉识别 (vision)

### 9.1 模块职责

集成 glm-4v-flash 视觉模型，支持屏幕截图和摄像头输入。

### 9.2 输入模式

| 模式 | 描述 | CLI 命令 |
|------|------|----------|
| 屏幕截图 | 全屏或区域截图 | `prome vision capture --full` |
| 区域选择 | 交互式区域选择 | `prome vision capture --select` |
| 摄像头 | 实时采集 | `prome vision camera --preview` |

### 9.3 核心类

**文件路径**: `prome-claw/vision/client/vision_client.py`

```python
class AsyncVisionClient:
    async def analyze(
        self,
        image: np.ndarray,
        prompt: str,
        source_type: SourceType = SourceType.SCREEN_CAPTURE,
    ) -> VisionResult:
        # 1. 检查缓存
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached:
                return cached
        
        # 2. 调用模型
        result = await self._call_model(image, prompt)
        
        # 3. 解析结果
        analysis = self._parse_model_response(result)
        
        return VisionResult.success(...)
```

---

## 10. 自动化控制 (automation)

### 10.1 模块职责

提供浏览器自动化和桌面控制能力。

### 10.2 核心类

**文件路径**: `prome-claw/automation/mouse_automation.py`

```python
class MouseController:
    def move_to(self, x: int, y: int, duration: float = 0.5) -> None:
        """移动鼠标"""
        pyautogui.moveTo(x, y, duration=duration)
    
    def click(self, x: int, y: int, button: str = 'left') -> None:
        """点击"""
        pyautogui.click(x, y, button=button)

class KeyboardController:
    def type_text(self, text: str, interval: float = 0.05) -> None:
        """输入文本"""
        pyautogui.typewrite(text, interval=interval)
    
    def hotkey(self, *keys: str) -> None:
        """组合键"""
        pyautogui.hotkey(*keys)

class BrowserAutomation:
    def open_url(self, url: str) -> bool:
        """打开 URL"""
        webbrowser.open(url)
    
    def navigate_to_url(self, url: str) -> bool:
        """导航到 URL（通过 Ctrl+L）"""
        self.keyboard.hotkey('ctrl', 'l')
        self.keyboard.type_text(url)
        self.keyboard.press('enter')
```

### 10.3 脚本执行

支持 JSON 格式的自动化脚本：

```json
{
  "actions": [
    {"type": "browser_open", "url": "https://example.com"},
    {"type": "wait", "seconds": 2},
    {"type": "mouse_click", "x": 100, "y": 200},
    {"type": "keyboard_type", "text": "Hello"},
    {"type": "screenshot", "path": "result.png"}
  ]
}
```

---

## 11. 认证适配 (auth)

### 11.1 模块职责

提供统一的认证接口，支持 API Key / OAuth2 / JWT 三种方式。

### 11.2 核心接口

**文件路径**: `prome-claw/auth/adapter.py`

```python
class IAuthAdapter(ABC):
    @abstractmethod
    async def authenticate(self, credentials: Dict) -> AuthContext:
        """认证"""
        ...
    
    @abstractmethod
    async def authorize(self, context: AuthContext, resource: str) -> bool:
        """授权"""
        ...
    
    @abstractmethod
    async def refresh_token(self, context: AuthContext) -> AuthContext:
        """刷新 Token"""
        ...
```

---

## 12. 配置中心 (config)

### 12.1 模块职责

提供统一的配置接口，支持 Env / Consul / Etcd 三种后端。

### 12.2 核心接口

**文件路径**: `prome-claw/config/provider.py`

```python
class IConfigProvider(ABC):
    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """获取配置"""
        ...
    
    @abstractmethod
    async def watch(self, key: str, callback: Callable) -> None:
        """监听配置变化（热加载）"""
        ...
    
    @abstractmethod
    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        ...
```

---

## 13. 命令行工具 (cli)

### 13.1 模块职责

提供完整的 CLI 工具集。

### 13.2 命令列表

| 命令 | 描述 |
|------|------|
| `prome-claw init` | 初始化配置 |
| `prome-claw doctor` | 健康检查 |
| `prome-claw server start` | 启动服务 |
| `prome-claw server stop` | 停止服务 |
| `prome-claw vision capture` | 屏幕截图分析 |
| `prome-claw vision camera` | 摄像头采集分析 |
| `prome-claw browser run` | 浏览器自动化 |
| `prome-claw intelligent run` | 智能自动化 |

### 13.3 核心实现

**文件路径**: `prome-claw/cli/main.py`

```python
app = typer.Typer(
    name="prome-claw",
    help="PROME self-evolving intelligent agent framework - Claw architecture CLI",
)

app.add_typer(init_cmd.app, name="init")
app.add_typer(doctor_cmd.app, name="doctor")
app.add_typer(server_cmd.app, name="server")
app.add_typer(vision_cmd.app, name="vision")
app.add_typer(browser_cmd.app, name="browser")
app.add_typer(intelligent_cmd.app, name="intelligent")
```

---

## 模块交互关系图

```
                    ┌─────────────────────────────────────────┐
                    │              CLI (cli)                   │
                    └────────────────┬────────────────────────┘
                                     │
                    ┌────────────────▼────────────────────────┐
                    │           Engine (core)                  │
                    │  ┌─────────────────────────────────┐    │
                    │  │     State Machine               │    │
                    │  └─────────────────────────────────┘    │
                    └──┬──────────┬──────────┬───────────┬────┘
                       │          │          │           │
         ┌─────────────▼──┐  ┌────▼────┐  ┌──▼────┐  ┌───▼─────┐
         │ Scheduler      │  │ Proxy   │  │ Plugin│  │ Metrics │
         │ (scheduler)    │  │ Manager │  │ Manager│  │(monitor)│
         └────────────────┘  │(downloader)│(parser)│  └─────────┘
                             └────┬────┘  └───┬────┘
                                  │           │
                    ┌─────────────▼───────────▼─────────────┐
                    │           Memory (memory)              │
                    │  ┌───────────┐ ┌──────────┐ ┌────────┐│
                    │  │Context RAM│ │Vector DB │ │Graph DB││
                    │  └───────────┘ └──────────┘ └────────┘│
                    └───────────────────────────────────────┘
                                     │
                    ┌────────────────▼────────────────────────┐
                    │      Sandbox + RL (sandbox + rl)         │
                    └─────────────────────────────────────────┘
                                     │
                    ┌────────────────▼────────────────────────┐
                    │    Vision + Automation (vision + automation)│
                    └─────────────────────────────────────────┘
```
