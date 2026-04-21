# Agent询问功能架构初稿

## 1. 需求概述

为agent添加"询问功能"，使其在执行模块或学习模块遇到疑惑时，能主动向用户请教。用户提供的指导作为参考建议（不完全依赖），agent据此继续执行任务，并输出疑问日志。

### 1.1 触发场景示例
- 不知道下一步要点哪里
- 知识归类存在疑惑，不确定如何分类
- 多次尝试失败，无法确定正确路径
- 规划器无法确定下一步动作

### 1.2 核心原则
- **主动性**：agent在遇到疑惑时主动询问
- **参考性**：用户指导仅供参考，不全信
- **可追溯**：完整记录询问过程和决策结果

---

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        询问功能架构                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────────┐    ┌───────────────┐  │
│  │  执行模块     │    │   询问管理器      │    │   学习模块     │  │
│  │ (InnerLoop)  │────│  (InquiryManager) │◄───│(LearningMgr)  │  │
│  │              │    │                  │    │               │  │
│  └──────────────┘    └────────┬─────────┘    └───────────────┘  │
│                               │                                 │
│                    ┌──────────▼──────────┐                      │
│                    │    疑惑检测器        │                      │
│                    │  (DoubtDetector)    │                      │
│                    └──────────┬──────────┘                      │
│                               │                                 │
│                    ┌──────────▼──────────┐                      │
│                    │    用户接口          │                      │
│                    │  (UserInterface)    │                      │
│                    └──────────┬──────────┘                      │
│                               │                                 │
│                    ┌──────────▼──────────┐                      │
│                    │   指导评估器         │                      │
│                    │(GuidanceEvaluator)  │                      │
│                    └──────────┬──────────┘                      │
│                               │                                 │
│                    ┌──────────▼──────────┐                      │
│                    │   疑问日志系统       │                      │
│                    │  (InquiryLogger)    │                      │
│                    └─────────────────────┘                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. 核心组件设计

### 3.1 询问管理器 (InquiryManager)

**职责**：管理询问生命周期，协调各组件交互

**核心功能**：
- 接收来自执行模块或学习模块的询问请求
- 调用疑惑检测器判断是否真正需要询问
- 通过用户接口展示问题
- 接收用户指导并传递给指导评估器
- 返回参考建议给请求模块
- 触发日志记录

**接口定义**：
```python
class InquiryManager:
    def request_inquiry(self, doubt: DoubtContext) -> GuidanceResult
    def cancel_inquiry(self, inquiry_id: str) -> bool
    def get_pending_inquiries(self) -> List[InquiryStatus]
```

### 3.2 疑惑检测器 (DoubtDetector)

**职责**：识别和判断执行/学习过程中的疑惑点

**触发条件**：
- 动作选择置信度低于阈值（如 < 0.6）
- 知识分类存在歧义（多个分类相似度接近）
- 连续失败次数超过阈值（如 >= 3次）
- 规划器无法确定下一步动作
- LLM返回空或模糊决策

**接口定义**：
```python
class DoubtDetector:
    def detect_doubt(self, context: ExecutionContext) -> Optional[DoubtContext]
    def calculate_confidence(self, decision: Decision) -> float
    def check_failure_threshold(self, task_id: str) -> bool
```

### 3.3 用户接口 (UserInterface)

**职责**：与用户进行交互，展示问题并接收反馈

**交互方式**：
- 命令行交互（CLI）
- 支持异步等待响应
- 超时处理机制

**接口定义**：
```python
class UserInterface:
    def ask_user(self, question: InquiryQuestion) -> UserResponse
    def show_options(self, options: List[Option]) -> UserChoice
    def notify_timeout(self, inquiry_id: str) -> None
```

### 3.4 指导评估器 (GuidanceEvaluator)

**职责**：评估用户指导的可信度，生成参考建议

**评估维度**：
- 与现有知识的兼容性
- 历史类似指导的成功率
- 逻辑一致性检查
- 可行性分析

**处理原则**：
- 用户指导作为参考权重（如 60%）
- 结合系统自身判断（如 40%）
- 生成综合参考建议

**接口定义**：
```python
class GuidanceEvaluator:
    def evaluate(self, user_guidance: str, context: DoubtContext) -> EvaluationResult
    def merge_with_knowledge(self, guidance: str, existing_knowledge: Knowledge) -> ReferenceAdvice
    def calculate_credibility(self, guidance: str, history: GuidanceHistory) -> float
```

### 3.5 疑问日志系统 (InquiryLogger)

**职责**：记录询问全过程，供后续分析和学习

**记录内容**：
- 疑惑发生的时间戳
- 疑惑类型（执行/学习/分类等）
- 疑惑发生位置（模块名、代码行等）
- 疑惑描述
- 用户提供的指导
- 评估后的参考建议
- 最终采用的决策
- 决策执行结果
- 置信度变化

**接口定义**：
```python
class InquiryLogger:
    def log_inquiry(self, inquiry_record: InquiryRecord) -> str
    def query_logs(self, filters: LogFilters) -> List[InquiryRecord]
    def export_logs(self, format: str = "json") -> str
```

---

## 4. 协作流程

### 4.1 主流程

```
步骤 1: 执行模块/学习模块检测到异常状态
    │
    ▼
步骤 2: 疑惑检测器分析上下文，确认是否需要询问
    │
    ▼（需要询问）
步骤 3: 构造DoubtContext，发送给询问管理器
    │
    ▼
步骤 4: 询问管理器调用用户接口展示问题
    │
    ▼
步骤 5: 用户收到问题并提供指导
    │
    ▼（超时则使用默认策略）
步骤 6: 指导评估器评估用户指导，生成参考建议
    │
    ▼
步骤 7: 请求模块接收参考建议，继续执行
    │
    ▼
步骤 8: 疑问日志系统记录全过程
    │
    ▼
步骤 9: 更新相关知识库，优化未来决策
```

### 4.2 超时处理流程

```
用户接口等待响应
    │
    ▼
超过设定时间（如30秒）
    │
    ▼
触发超时处理
    │
    ├─ 选项A: 使用系统默认策略
    ├─ 选项B: 暂停等待（可配置最大等待时间）
    └─ 选项C: 跳过该疑惑点，记录日志后继续
```

### 4.3 多疑惑处理

```
同时出现多个疑惑
    │
    ▼
疑惑检测器计算优先级
    │
    ▼
按优先级依次询问（或合并相关问题）
    │
    ▼
批量展示给用户
    │
    ▼
逐个接收指导
```

---

## 5. 数据结构定义

### 5.1 疑惑上下文 (DoubtContext)
```python
@dataclass
class DoubtContext:
    inquiry_id: str                      # 唯一标识
    doubt_type: DoubtType                # 疑惑类型
    source_module: str                   # 来源模块
    timestamp: datetime                  # 发生时间
    description: str                     # 疑惑描述
    current_state: Any                   # 当前状态
    available_options: List[Option]      # 可选方案
    confidence_score: float              # 置信度
    failure_count: int                   # 失败次数
    metadata: Dict[str, Any]             # 附加信息
```

### 5.2 用户响应 (UserResponse)
```python
@dataclass
class UserResponse:
    inquiry_id: str                      # 对应询问ID
    response_type: ResponseType          # 响应类型
    guidance_text: str                   # 指导内容
    selected_option: Optional[str]       # 选择的选项
    confidence: float                    # 用户对自身指导的信心
    timestamp: datetime                  # 响应时间
    is_timeout: bool                     # 是否超时
```

### 5.3 参考建议 (ReferenceAdvice)
```python
@dataclass
class ReferenceAdvice:
    inquiry_id: str                      # 对应询问ID
    original_guidance: str               # 原始用户指导
    evaluated_guidance: str              # 评估后指导
    credibility_score: float             # 可信度评分
    suggested_action: Action             # 建议动作
    reasoning: str                       # 推理过程
    merge_ratio: Dict[str, float]        # 权重分配
```

### 5.4 疑问日志 (InquiryRecord)
```python
@dataclass
class InquiryRecord:
    record_id: str                       # 记录ID
    inquiry_id: str                      # 询问ID
    doubt_context: DoubtContext          # 疑惑上下文
    user_response: UserResponse          # 用户响应
    reference_advice: ReferenceAdvice    # 参考建议
    final_decision: str                  # 最终决策
    execution_result: Any                # 执行结果
    confidence_delta: float              # 置信度变化
    timestamp_created: datetime          # 创建时间
    timestamp_resolved: datetime         # 解决时间
```

---

## 6. 日志格式设计

### 6.1 JSON格式示例
```json
{
    "record_id": "inq_20260416_001",
    "inquiry_id": "doubt_20260416_001",
    "doubt_context": {
        "doubt_type": "action_selection",
        "source_module": "InnerLoop.step",
        "timestamp": "2026-04-16T10:30:00",
        "description": "无法确定下一步点击位置，存在3个候选目标",
        "confidence_score": 0.35,
        "available_options": [
            {"id": "opt_1", "description": "点击按钮A", "confidence": 0.35},
            {"id": "opt_2", "description": "点击按钮B", "confidence": 0.33},
            {"id": "opt_3", "description": "点击按钮C", "confidence": 0.32}
        ]
    },
    "user_response": {
        "guidance_text": "建议先点击按钮A试试",
        "selected_option": "opt_1",
        "timestamp": "2026-04-16T10:30:25",
        "is_timeout": false
    },
    "reference_advice": {
        "original_guidance": "建议先点击按钮A试试",
        "evaluated_guidance": "点击按钮A（用户建议+系统验证）",
        "credibility_score": 0.72,
        "suggested_action": {"skill_name": "click", "parameters": {"x": 100, "y": 200}},
        "merge_ratio": {"user": 0.6, "system": 0.4}
    },
    "final_decision": "点击按钮A",
    "execution_result": {"success": true, "message": "点击成功"},
    "confidence_delta": 0.35
}
```

### 6.2 日志存储策略
- **文件存储**：`logs/inquiries/` 目录下按日期归档
- **命名规则**：`inquiry_YYYYMMDD.json`
- **保留策略**：默认保留30天，可配置

---

## 7. 配置项设计

### 7.1 InquiryConfig
```python
@dataclass
class InquiryConfig:
    # 疑惑检测
    confidence_threshold: float = 0.6    # 置信度阈值
    failure_threshold: int = 3           # 失败次数阈值
    
    # 用户交互
    timeout_seconds: int = 30            # 询问超时时间
    max_pending_inquiries: int = 5       # 最大等待询问数
    
    # 指导评估
    user_guidance_weight: float = 0.6    # 用户指导权重
    system_judgment_weight: float = 0.4  # 系统判断权重
    min_credibility_threshold: float = 0.3  # 最低可信度
    
    # 日志配置
    log_directory: str = "logs/inquiries"
    log_retention_days: int = 30         # 日志保留天数
    export_format: str = "json"          # 导出格式
    
    # 超时处理策略
    timeout_action: TimeoutAction = TimeoutAction.USE_DEFAULT
```

### 7.2 枚举类型
```python
class DoubtType(Enum):
    ACTION_SELECTION = "action_selection"      # 动作选择疑惑
    KNOWLEDGE_CLASSIFICATION = "classification" # 知识分类疑惑
    PLANNING_FAILURE = "planning_failure"       # 规划失败
    EXECUTION_ERROR = "execution_error"         # 执行错误
    AMBIGUOUS_STATE = "ambiguous_state"         # 状态模糊

class TimeoutAction(Enum):
    USE_DEFAULT = "use_default"    # 使用默认策略
    WAIT = "wait"                  # 继续等待
    SKIP = "skip"                  # 跳过
```

---

## 8. 模块集成方案

### 8.1 执行模块集成 (InnerLoop)

```python
# 在InnerLoop.step()中集成
def step(self, current_state, goal):
    # ... 现有逻辑 ...
    
    # 检测疑惑
    doubt = self.doubt_detector.detect_doubt(execution_context)
    if doubt:
        # 发起询问
        advice = self.inquiry_manager.request_inquiry(doubt)
        # 使用参考建议调整决策
        action = self.adjust_action_with_advice(action, advice)
    
    # ... 继续执行 ...
```

### 8.2 学习模块集成 (LearningManager)

```python
# 在学习过程中集成
def classify_knowledge(self, knowledge_item):
    # ... 现有逻辑 ...
    
    # 检测分类疑惑
    doubt = self.doubt_detector.detect_classification_doubt(knowledge_item)
    if doubt:
        # 发起询问
        advice = self.inquiry_manager.request_inquiry(doubt)
        # 使用参考建议进行分类
        category = self.adjust_classification_with_advice(category, advice)
    
    # ... 继续学习 ...
```

### 8.3 依赖注入

```python
# 在MetaController中初始化
async def start(self):
    # ... 现有初始化 ...
    
    # 初始化询问功能
    inquiry_config = InquiryConfig()
    doubt_detector = DoubtDetector(inquiry_config)
    user_interface = UserInterface()
    guidance_evaluator = GuidanceEvaluator(inquiry_config)
    inquiry_logger = InquiryLogger(inquiry_config)
    
    self.inquiry_manager = InquiryManager(
        config=inquiry_config,
        doubt_detector=doubt_detector,
        user_interface=user_interface,
        guidance_evaluator=guidance_evaluator,
        inquiry_logger=inquiry_logger,
        event_bus=get_event_bus()
    )
```

---

## 9. 异常处理

### 9.1 异常情况
- 用户接口初始化失败 → 降级为不询问模式
- 日志写入失败 → 记录到备用日志，不阻塞主流程
- 评估器异常 → 直接使用用户原始指导
- 超时未响应 → 根据配置的超时策略处理

### 9.2 降级策略
```
正常模式 → 询问失败 → 降级模式
    │
    ├─ 降级1: 仅记录疑惑，不询问
    ├─ 降级2: 使用系统默认策略
    └─ 降级3: 跳过疑惑点继续执行
```

---

## 10. 后续优化方向

1. **学习优化**：基于历史询问日志，减少同类疑惑的询问频率
2. **智能合并**：将相关疑惑合并为单一问题，减少用户交互次数
3. **优先级动态调整**：根据任务紧急程度调整询问优先级
4. **多模态交互**：支持图片、语音等多种交互方式
5. **用户画像**：根据用户历史回答偏好优化询问策略
6. **自动化学习**：从用户指导中自动学习，提升系统决策能力
