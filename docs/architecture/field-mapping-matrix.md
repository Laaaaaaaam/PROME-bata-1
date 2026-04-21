# OAR字段映射矩阵表

> 生成日期：2026-04-19
> 来源：P0-pre-3 字段映射兼容性验证
> 状态：待评审

---

## 一、映射说明

| 符号 | 含义 |
|------|------|
| ✅ 直接映射 | 源字段与目标字段类型和语义完全匹配，可直接赋值 |
| 🔄 推导映射 | 源字段与目标字段类型或语义不完全匹配，需要逻辑推导 |
| ❌ 无法映射 | 源数据中无对应字段，需要新设计或从其他系统获取 |
| ⚠️ 部分映射 | 源字段只能部分满足目标字段需求 |

---

## 二、ActionResult → Reaction 字段映射

| Reaction字段 | 类型 | ActionResult源字段 | 映射方式 | 映射逻辑 | 风险等级 |
|-------------|------|-------------------|---------|---------|---------|
| reaction_id | str | 无 | ❌ 新生成 | 生成UUID | 🟢 低 |
| action_id | str | metadata.skill_name | ⚠️ 部分映射 | 优先取metadata.skill_name，否则生成 | 🟡 中（依赖metadata存在） |
| success | bool | success | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| actual_observation | Observation | after_state_id | ⚠️ 部分映射 | 仅能获取state_id，缺少elements/raw_frame | 🟠 高（Observation不完整） |
| error_type | str | message | 🔄 推导映射 | 从message字符串匹配错误类型映射表 | 🟡 中（依赖映射表完整性） |
| error_message | str | message | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| duration_ms | float | execution_time_ms | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| reward | float | 无+ActionEdge.avg_reward | 🔄 推导映射 | 优先从关联ActionEdge.avg_reward获取，否则默认值 | 🟠 高（需要关联ActionEdge） |
| knowledge_hints | List[str] | 无 | ❌ 无法映射 | P0-pre阶段标记为"待设计" | 🔴 高（需要新设计） |

**映射统计**：
- 直接映射：3/9 (33%)
- 推导映射：2/9 (22%)
- 部分映射：2/9 (22%)
- 无法映射：1/9 (11%)
- 其他：1/9 (11%)

**核心字段覆盖率**（reaction_id, action_id, success, error_type）：4/4 = 100%

---

## 三、ExecutionLog → Reaction 字段映射

| Reaction字段 | 类型 | ExecutionLog源字段 | 映射方式 | 映射逻辑 | 风险等级 |
|-------------|------|-------------------|---------|---------|---------|
| reaction_id | str | 无 | ❌ 新生成 | 生成UUID | 🟢 低 |
| action_id | str | action.action_id / action.skill_name | ✅ 直接映射 | 优先取action.action_id，否则取skill_name | 🟢 低 |
| success | bool | success | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| actual_observation | Observation | post_state | ✅ 直接映射 | 从post_state构建Observation | 🟢 低（比ActionResult更完整） |
| error_type | str | error_delta | 🔄 推导映射 | 从error_delta字符串匹配错误类型 | 🟡 中（依赖映射表完整性） |
| error_message | str | error_delta / actual_feedback.error | ✅ 直接映射 | 优先取error_delta，否则取actual_feedback.error | 🟢 低 |
| duration_ms | float | 无 | ❌ 无法映射 | ExecutionLog无执行时长字段 | 🔴 高（数据缺失） |
| reward | float | 无 | 🔄 推导映射 | 根据success推导：成功=0.5，失败=-0.3 | 🟠 高（非真实reward） |
| knowledge_hints | List[str] | 无 | ❌ 无法映射 | P0-pre阶段标记为"待设计" | 🔴 高（需要新设计） |

**映射统计**：
- 直接映射：4/9 (44%)
- 推导映射：2/9 (22%)
- 部分映射：0/9 (0%)
- 无法映射：2/9 (22%)
- 其他：1/9 (11%)

**核心字段覆盖率**（reaction_id, action_id, success, error_type）：4/4 = 100%

---

## 四、ActionEdge → UnifiedAction 字段映射

| UnifiedAction字段 | 类型 | ActionEdge源字段 | 映射方式 | 映射逻辑 | 风险等级 |
|------------------|------|-----------------|---------|---------|---------|
| action_id | str | edge_id | ✅ 直接映射 | 直接使用edge_id | 🟢 低 |
| skill_name | str | action.skill_name | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| parameters | Dict | action.parameters | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| from_state_id | str | from_state_id | ✅ 直接映射 | 直接赋值 | 🟢 低 |
| expected_outcome | Dict | avg_reward + visits | 🔄 推导映射 | 根据avg_reward和visits构建outcome描述 | 🟡 中（avg_reward是标量，expected_outcome是Dict） |
| reasoning | str | 无 | ❌ 无法映射 | 需要LLM生成或从其他上下文推导 | 🔴 高（需要新设计） |

**映射统计**：
- 直接映射：4/6 (67%)
- 推导映射：1/6 (17%)
- 部分映射：0/6 (0%)
- 无法映射：1/6 (17%)

**核心字段覆盖率**（action_id, skill_name, parameters, from_state_id）：4/4 = 100%

---

## 五、关键发现

### 5.1 可直接映射的字段（低优先级处理）

| 字段 | 来源 | 说明 |
|------|------|------|
| success | ActionResult/ExecutionLog | 布尔值，直接映射 |
| error_message | ActionResult.message/ExecutionLog.error_delta | 字符串，直接映射 |
| duration_ms | ActionResult.execution_time_ms | 浮点数，直接映射 |
| action_id | ExecutionLog.action.action_id | 字符串/UUID，直接映射 |
| skill_name | ActionEdge.action.skill_name | 字符串，直接映射 |
| parameters | ActionEdge.action.parameters | 字典，直接映射 |
| from_state_id | ActionEdge.from_state_id | 字符串，直接映射 |

### 5.2 需要推导的字段（中优先级处理）

| 字段 | 来源 | 推导逻辑 | 风险 |
|------|------|---------|------|
| error_type | message/error_delta | 字符串匹配映射表 | 映射表可能不完整 |
| reward | ActionEdge.avg_reward | 标量直接使用，或根据success推导 | 非真实reward值 |
| expected_outcome | avg_reward + visits | 构建包含置信度和描述的Dict | avg_reward是标量，语义有限 |

### 5.3 无法映射的字段（高优先级设计）

| 字段 | 缺失原因 | 建议解决方案 | 优先级 |
|------|---------|-------------|-------|
| knowledge_hints | 源数据中无对应字段 | 需要从执行上下文、UI状态、用户行为等多维度推导 | P1阶段解决 |
| reasoning | 源数据中无对应字段 | 需要LLM基于ActionEdge历史生成推理过程 | P0阶段设计 |
| duration_ms (ExecutionLog) | ExecutionLog无此字段 | 在ExecutionLog创建时补充记录执行时长 | P0阶段修改ExecutionLog定义 |
| actual_observation (ActionResult) | ActionResult只有state_id | 需要补充完整的Observation结构 | P1阶段修改Archivist输出 |

---

## 六、结论

### 6.1 总体映射率

| 转换路径 | 总字段数 | 直接映射 | 推导映射 | 部分映射 | 无法映射 | 核心字段覆盖率 |
|---------|---------|---------|---------|---------|---------|---------------|
| ActionResult→Reaction | 9 | 3 (33%) | 2 (22%) | 2 (22%) | 1 (11%) | 100% |
| ExecutionLog→Reaction | 9 | 4 (44%) | 2 (22%) | 0 (0%) | 2 (22%) | 100% |
| ActionEdge→UnifiedAction | 6 | 4 (67%) | 1 (17%) | 0 (0%) | 1 (17%) | 100% |

### 6.2 P0阶段必须解决

1. **duration_ms缺失**：ExecutionLog需要补充execution_time_ms字段
2. **reasoning字段设计**：需要定义reasoning的生成逻辑（LLM或规则）

### 6.3 P1阶段需要解决

1. **knowledge_hints设计**：需要定义知识线索的提取规则
2. **actual_observation完整性**：ActionResult需要输出完整Observation
3. **reward准确性**：需要从真实系统获取reward，而非推导值
