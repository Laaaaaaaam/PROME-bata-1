# OpenClaw 对标与差距分析

> 版本: v1.0 | 日期: 2026-04-11 | 作者: PROME-Claw-Architect | 溯源: GitHub openclaw/openclaw + docs/01-PROME需求基线.md

---

## 1. OpenClaw 架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        OpenClaw 架构 (Node.js/TypeScript)                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Gateway (控制平面)                             │   │
│   │   ┌──────────────┬──────────────┬──────────────────────────┐   │   │
│   │   │  Channel     │  Session     │  Tool Registry           │   │   │
│   │   │  Router      │  Manager     │  (Browser/Canvas/Cron)   │   │   │
│   │   └──────────────┴──────────────┴──────────────────────────┘   │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Multi-Agent Layer                             │   │
│   │   ┌──────────────┬──────────────┬──────────────────────────┐   │   │
│   │   │  Workspace   │  Agent       │  Skill System            │   │   │
│   │   │  Isolation   │  Router      │  (Bundled/Managed/Custom)│   │   │
│   │   └──────────────┴──────────────┴──────────────────────────┘   │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Channel Adapters (20+)                        │   │
│   │   WhatsApp | Telegram | Slack | Discord | Signal | iMessage     │   │
│   │   IRC | Teams | Matrix | WeChat | LINE | ... | WebChat         │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Model Integration                             │   │
│   │   ┌──────────────┬──────────────┬──────────────────────────┐   │   │
│   │   │  OAuth       │  API Key     │  Failover/Rotation       │   │   │
│   │   │  (ChatGPT)   │  (Multi)     │  (Profile-based)         │   │   │
│   │   └──────────────┴──────────────┴──────────────────────────┘   │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Companion Apps                                │   │
│   │   macOS Menu Bar | iOS App | Android App | Live Canvas          │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Security Layer                                │   │
│   │   DM Pairing | Allowlist | openclaw doctor | Policy Engine      │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### OpenClaw 核心设计思想

| 设计维度 | OpenClaw 思想 | 关键词 |
|----------|--------------|--------|
| Engine | Gateway 单体控制平面，事件驱动 | Gateway, Session, Channel Router |
| Scheduler | 多Agent路由 + Workspace隔离 | Agent Router, Workspace Isolation |
| Downloader | Channel Adapter 多源接入 | 20+ Channel Adapters, DM Pairing |
| Parser | Skill System (Bundled/Managed/Custom) | Tool Registry, Skill Plugin |
| Pipeline | Model Integration + Failover | OAuth, API Key, Profile Rotation |
| Security | DM Pairing + Allowlist + doctor | dmPolicy, allowFrom, pairing code |

---

## 2. 差距分析表

| OpenClaw 能力 | PROME 需求 | 差距 | 适配方案 |
|--------------|-----------|------|----------|
| **Gateway 控制平面** (Node.js) | 三环编排器 (Python) | 语言栈完全不同；PROME 需要状态机驱动的 Inner→Middle→Outer 流转，OpenClaw 是事件驱动的 Channel→Agent 路由 | Prome-Claw 用 Python 重写 IEngine，映射为 ThreeLoopOrchestrator |
| **Channel Router** (20+ 消息通道) | PROME 无多通道需求 | PROME 是单用户本地智能体，不需要 WhatsApp/Telegram 等通道适配 | Prome-Claw 不实现 Channel Router，改为 TaskInput 接口 |
| **Session Manager** | PROME 有 ContextRAM (短期记忆) | OpenClaw Session 是对话级会话管理；PROME ContextRAM 是执行日志环形缓冲 | Prome-Claw 的 IScheduler 管理 Session + ContextRAM 统一生命周期 |
| **Multi-Agent Router** | PROME 单 Agent 三环模式 | OpenClaw 支持多 Agent 路由到隔离 Workspace；PROME 是单 Agent 三环自进化 | Prome-Claw 保留单 Agent 模式，IScheduler 调度三环而非多 Agent |
| **Skill System** (Bundled/Managed/Custom) | PROME 技能库 (Primitives + SelfWriter + Evaluator) | OpenClaw Skill 是静态注册+插件式；PROME 需要运行时自动生成+安全检查+评估 | Prome-Claw 的 IPlugin 必须支持动态生成+评估+注册闭环 |
| **Model Integration** (OAuth + Failover) | PROME LLMProvider (OpenAI/智谱) | OpenClaw 支持 OAuth 认证+Profile 轮转+自动 Failover；PROME 仅 API Key 直连 | Prome-Claw 的 IProxyManager 需增加 OAuth+Failover+轮转 |
| **DM Security** (Pairing + Allowlist) | PROME 安全沙盒 (AST+受限执行+资源限制) | OpenClaw 安全是消息级 DM 策略；PROME 安全是代码级沙盒隔离 | Prome-Claw 保留 PROME 的代码沙盒，新增 IMetrics 审计 |
| **Companion Apps** (macOS/iOS/Android) | PROME Flask Dashboard | OpenClaw 有原生 Companion App；PROME 仅有 Web Dashboard | Prome-Claw 暂不实现 Companion App，保留 Web Dashboard |
| **Voice Wake + Talk Mode** | PROME 无语音需求 | OpenClaw 支持语音唤醒+TTS；PROME 无此需求 | Prome-Claw 不实现语音模块 |
| **Live Canvas (A2UI)** | PROME 无 Canvas 需求 | OpenClaw 有 Agent 驱动的可视化 Canvas | Prome-Claw 不实现 Canvas |
| **Onboarding + doctor CLI** | PROME 无 CLI 工具 | OpenClaw 有完善的 onboard/doctor/update CLI | Prome-Claw 需设计 CLI 工具用于配置校验和健康检查 |
| **Daemon (launchd/systemd)** | PROME 无守护进程 | OpenClaw 支持 Gateway Daemon 常驻运行 | Prome-Claw 需设计进程管理器支持后台运行 |
| **Memory/Vector/Graph** | PROME 三层记忆 | OpenClaw 无内置记忆层 | Prome-Claw 必须自建完整记忆系统 (IEngine 内嵌) |
| **RL Training** | PROME 沙盒+RL+假设验证 | OpenClaw 无 RL 模块 | Prome-Claw 必须自建 RL 训练闭环 |
| **Monitoring** | PROME 需要 Prometheus | OpenClaw 无内置可观测性 | Prome-Claw 的 IMetrics 必须导出 Prometheus 指标 |
| **Config Center** | PROME 需要动态配置 | OpenClaw 使用静态 YAML/ENV | Prome-Claw 需支持远程配置中心+热加载 |

---

## 3. 三个适配性增强设计

### 增强设计 1：PROME 统一认证适配层

**问题**：OpenClaw 使用简单 DM Pairing 策略，PROME 需要企业级统一认证。

**设计**：

```
┌──────────────────────────────────────────────────────┐
│              IAuthAdapter (统一认证接口)                │
├──────────────────────────────────────────────────────┤
│                                                      │
│   ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│   │ APIKeyAuth │  │  OAuth2    │  │  JWTAuth   │   │
│   │ (默认)     │  │ (企业)     │  │ (微服务)   │   │
│   └────────────┘  └────────────┘  └────────────┘   │
│                                                      │
│   接口:                                              │
│   - authenticate(credentials) → AuthContext          │
│   - authorize(context, resource) → bool              │
│   - refresh_token(context) → AuthContext              │
│                                                      │
└──────────────────────────────────────────────────────┘
```

**适配点**：IProxyManager 调用 IAuthAdapter 获取认证上下文，而非硬编码 API Key。支持从 API Key 无缝升级到 OAuth2/JWT。

---

### 增强设计 2：配置中心适配层

**问题**：PROME 使用 .env 静态文件，无法动态热加载；OpenClaw 使用 YAML 配置同样无热加载。

**设计**：

```
┌──────────────────────────────────────────────────────┐
│            IConfigProvider (配置中心接口)               │
├──────────────────────────────────────────────────────┤
│                                                      │
│   ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│   │ EnvConfig  │  │  Consul    │  │  Etcd      │   │
│   │ (默认)     │  │ (云原生)   │  │ (K8s)      │   │
│   └────────────┘  └────────────┘  └────────────┘   │
│                                                      │
│   接口:                                              │
│   - get(key) → value                                 │
│   - watch(key, callback) → void  (热加载)            │
│   - get_all() → Dict                                 │
│                                                      │
└──────────────────────────────────────────────────────┘
```

**适配点**：IScheduler 启动时从 IConfigProvider 加载配置，watch 关键配置项实现热加载。默认使用 EnvConfig (兼容现有 .env)，可切换到 Consul/Etcd。

---

### 增强设计 3：Prometheus 监控适配层

**问题**：PROME 和 OpenClaw 均无内置可观测性，无法对接 Prometheus/Grafana。

**设计**：

```
┌──────────────────────────────────────────────────────┐
│              IMetrics (监控指标接口)                    │
├──────────────────────────────────────────────────────┤
│                                                      │
│   ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│   │ Prometheus │  │  Noop      │  │  FileLog   │   │
│   │ (生产)     │  │ (测试)     │  │ (调试)     │   │
│   └────────────┘  └────────────┘  └────────────┘   │
│                                                      │
│   指标维度:                                          │
│   - prome_loop_duration_seconds (三环各阶段耗时)      │
│   - prome_llm_call_total (LLM调用计数)               │
│   - prome_llm_cache_hit_ratio (缓存命中率)           │
│   - prome_memory_access_latency_seconds (记忆延迟)    │
│   - prome_skill_execution_total (技能执行计数)        │
│   - prome_skill_evaluation_score (技能评估分数)       │
│   - prome_rl_training_reward (RL训练奖励)            │
│   - prome_error_total (错误计数, 按类型分类)          │
│                                                      │
│   接口:                                              │
│   - counter(name, labels) → Counter                  │
│   - histogram(name, labels, buckets) → Histogram     │
│   - gauge(name, labels) → Gauge                      │
│   - start_http_server(port) → void                   │
│                                                      │
└──────────────────────────────────────────────────────┘
```

**适配点**：IEngine/IScheduler/IPlugin/IProxyManager/IMetrics 五大核心模块均注入 IMetrics 实例，在关键路径埋点。默认使用 Noop (零开销)，生产环境切换到 Prometheus。

---

## 4. OpenClaw 可借鉴的设计模式

| 模式 | OpenClaw 实现 | Prome-Claw 借鉴方向 |
|------|--------------|-------------------|
| **Plugin Registry** | Skill System (Bundled/Managed/Custom 三级) | IPlugin 接口设计为三级：Built-in / Managed / Dynamic(SelfWriter生成) |
| **Profile Rotation** | Model failover + Auth profile rotation | IProxyManager 支持 Provider Profile 轮转 + 自动 Failover |
| **Channel Abstraction** | 统一 Channel Adapter 接口 | IPlugin 的输入输出统一为 TaskInput/TaskOutput 抽象 |
| **Daemon Mode** | launchd/systemd user service | Prome-Claw 支持 systemd/launchd 守护进程模式 |
| **Doctor CLI** | `openclaw doctor` 健康检查 | Prome-Claw 提供 `prome-claw doctor` 配置校验+依赖检查 |
| **Onboarding** | `openclaw onboard` 引导式安装 | Prome-Claw 提供 `prome-claw init` 交互式初始化 |
