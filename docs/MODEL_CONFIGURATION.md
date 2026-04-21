# PROME系统角色模型配置方案

## 配置概述

本文档详细说明了PROME系统中每个角色的模型配置方案，确保系统高效运行并避免并发冲突。

---

## 一、角色与模型映射

### 1. 三脑架构

| 角色 | 推荐模型 | 并发限制 | 功能描述 |
|------|---------|---------|---------|
| **Archivist (记录者)** | `GLM-4-Flash` | 200 | 记录游戏状态、生成L0日志 |
| **Planner (规划者)** | 无需LLM | - | UCB算法策略选择 |
| **Actor (执行者)** | 无需LLM | - | 执行鼠标键盘操作 |

### 2. 三环系统

| 角色 | 推荐模型 | 并发限制 | 功能描述 |
|------|---------|---------|---------|
| **Inner Loop (内层循环)** | `GLM-Z1-Flash` | 30 | ReAct推理、实时决策 |
| **Middle Loop (中层循环)** | `GLM-4.1V-Thinking-Flash` | 5 | 失败分析、假设生成 |
| **Outer Loop (外层循环)** | `DeepSeek V3.2` | 无限制 | 技能蒸馏、代码生成 |

### 3. 视觉系统

| 角色 | 推荐模型 | 并发限制 | 功能描述 |
|------|---------|---------|---------|
| **Screen Analyzer** | `GLM-4V-Flash` | 10 | 屏幕分析、UI元素识别 |
| **Model Client** | `GLM-Z1-Flash` | 30 | 方案生成、操作规划 |

### 4. 蒸馏系统

| 角色 | 推荐模型 | 并发限制 | 功能描述 |
|------|---------|---------|---------|
| **L0→L1** | `GLM-4-Flash` | 200 | 房间知识提炼 |
| **Self Writer** | `DeepSeek V3.2` | 无限制 | 技能代码生成 |

### 5. 向量系统

| 角色 | 推荐模型 | 并发限制 | 功能描述 |
|------|---------|---------|---------|
| **Embedding** | `Embedding-3` | 50 | 文本向量化 |

---

## 二、模型选择理由

### 主决策模型: GLM-Z1-Flash

**选择理由**：
- ✅ 高并发支持 (30)
- ✅ 快速响应，适合实时决策
- ✅ 支持thinking模式
- ✅ 成本效益高

**适用场景**：
- Inner Loop实时决策
- 方案生成
- 快速推理

### 视觉模型: GLM-4V-Flash

**选择理由**：
- ✅ 图像理解能力强
- ✅ 并发支持适中 (10)
- ✅ 适合屏幕分析
- ✅ 支持多模态输入

**适用场景**：
- 屏幕截图分析
- UI元素识别
- 卡牌图像理解

### 深度思考模型: GLM-4.1V-Thinking-Flash

**选择理由**：
- ✅ 深度思考能力
- ✅ 支持复杂推理
- ✅ 适合失败分析
- ✅ 并发适中 (5)

**适用场景**：
- Middle Loop失败分析
- 复杂问题推理
- 假设生成

### 代码生成模型: DeepSeek V3.2

**选择理由**：
- ✅ 代码生成能力强
- ✅ 无并发限制
- ✅ 适合技能蒸馏
- ✅ 支持复杂逻辑

**适用场景**：
- Outer Loop技能生成
- 代码模板生成
- 自动化脚本编写

---

## 三、并发冲突避免策略

### 高风险配置

| 模型 | 并发限制 | 避免策略 |
|------|---------|---------|
| `GLM-4.7-Flash` | 1 | ❌ 不推荐使用 |
| `GLM-4.6V-Flash` | 1 | ❌ 不推荐使用 |
| `CogView-3-Flash` | 1 | ⚠️ 仅用于图像生成 |

### 推荐配置

| 模型 | 并发限制 | 使用策略 |
|------|---------|---------|
| `GLM-Z1-Flash` | 30 | ✅ 主决策模型 |
| `GLM-4-Flash` | 200 | ✅ 高并发任务 |
| `GLM-4V-Flash` | 10 | ✅ 视觉分析 |
| `Embedding-3` | 50 | ✅ 向量化 |

---

## 四、配置文件

### .env 配置

```env
# LLM settings
llm_api_key=your_api_key_here

# 主决策模型 (Inner Loop) - 高并发，快速响应
llm_model=glm-z1-flash

# 视觉模型 (Screen Analyzer) - 图像理解
llm_vision_model=glm-4v-flash

# 深度思考模型 (Middle Loop) - 失败分析
llm_thinking_model=glm-4.1v-thinking-flash

# 代码生成模型 (Outer Loop) - 技能蒸馏
llm_code_model=deepseek-v3.2

# 嵌入模型 - 向量化
embedding_model=embedding-3

# 通用参数
llm_max_tokens=4096
llm_temperature=0.7
llm_enable_thinking=true
```

---

## 五、使用示例

### 1. Inner Loop决策

```python
from prome.llm.provider import LLMProvider

llm = LLMProvider()

# 自动使用主决策模型
response = llm.generate("分析当前游戏状态，选择最优动作")
```

### 2. 视觉分析

```python
# 自动路由到视觉模型
response = llm.generate_with_vision(
    prompt="分析这张屏幕截图",
    image_base64=screen_base64
)
```

### 3. 深度思考

```python
# 使用思考模型
analysis = llm.generate_thinking("分析失败原因：动作执行超时")
```

### 4. 代码生成

```python
# 使用代码模型
code = llm.generate_code("生成一个卡牌点击技能函数")
```

---

## 六、Prompt配置状态

### ✅ 已配置

- [x] Archivist: 事实记录prompt
- [x] Inner Loop: ReAct决策prompt
- [x] Middle Loop: 失败分析prompt
- [x] Outer Loop: 代码生成prompt
- [x] Self Writer: 技能生成prompt
- [x] Screen Analyzer: 屏幕分析prompt
- [x] L0→L1: 知识提炼prompt

### ⚠️ 需要优化

- [ ] 卡牌游戏专用prompt
- [ ] 游戏规则理解prompt
- [ ] 对手行为预测prompt

---

## 七、监控与调优

### 性能指标

| 指标 | 目标值 | 监控方法 |
|------|--------|---------|
| 响应时间 | <500ms | 日志记录 |
| 并发使用率 | <80% | API监控 |
| 错误率 | <5% | 异常统计 |
| 成本控制 | 预算内 | 账单监控 |

### 调优建议

1. **高并发场景**: 使用 `GLM-4-Flash` (并发200)
2. **复杂推理**: 使用 `GLM-4.1V-Thinking-Flash`
3. **代码生成**: 使用 `DeepSeek V3.2`
4. **视觉任务**: 使用 `GLM-4V-Flash`

---

## 八、总结

本配置方案确保：

✅ **避免并发冲突**: 使用高并发模型
✅ **性能优化**: 快速响应模型用于实时决策
✅ **功能完整**: 覆盖所有角色需求
✅ **成本控制**: 合理使用模型资源
✅ **可扩展性**: 支持未来功能扩展

**推荐配置**: 方案A (性能优先)
