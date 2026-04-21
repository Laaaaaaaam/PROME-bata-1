# PROME 原子化架构更新方案

> **创建时间**: 2026-04-19  
> **状态**: 探讨中  
> **来源**: DCALL 十一轮探讨报告  
> **最新修订**: 2026-04-19（第十六轮：DC1/DC2/DC3真实探讨收敛，执行语义形式化定义、价值主张量化、架构回退决策树）  
> **目标工期**: 约20周（1人全职）/ 约10周（2人并行）

---

## 📋 文档分析概要

| 项目 | 内容 |
|------|------|
| 文档来源 | DCALL十一轮探讨报告 |
| 文档类型 | 原子化架构设计方案 + 实施计划 |
| 分析时间 | 2026-04-19 |
| 核心摘要 | 将PROME系统从"维度化架构"演进为"分层原子+执行引擎+意图驱动"的原子化架构，通过L1-L4分层原子和意图驱动执行图，实现高度灵活、自适应的系统能力。采用渐进式实施：分层原子定义 → 执行引擎 → 意图驱动 → 迁移验证 |

---

## 🏗️ 架构总览

### 当前架构问题（维度化架构遗留）

| 问题ID | 问题描述 | 严重程度 |
|--------|---------|---------|
| F001 | 维度间通信成本高（事件序列化/反序列化） | 高 |
| F002 | 跨域需求需要额外协调者 | 高 |
| F003 | 维度边界调试复杂 | 中 |
| F004 | 静态划分无法适应需求快速变化 | 高 |
| F005 | 各维度优化目标不同，难以全局最优 | 中 |
| F006 | 预留接口可能过时 | 中 |

### 目标架构：分层原子+意图驱动

```
PROME 系统 = 分层原子库 + 执行引擎 + 意图驱动层

分层原子库：
├── L1 基础原子（约20个）：不可再分，直接操作硬件/API
├── L2 复合原子（约50个）：由L1组合，对外表现为原子
├── L3 流程原子（约30个）：由L2组合，表示业务意图
└── L4 策略原子（约20个）：由L3组合，表示决策逻辑

执行引擎：
├── 原子调度器
├── 状态追踪器
├── 异常处理器
└── 执行图引擎

意图驱动层：
├── 意图解析器
├── 执行图生成器
├── 知识库系统
└── 学习器
```

### 原子分层示例（第十三轮修订：L0-L4五层+组合子分离）

```
L0 硬件原子（直接操作硬件，约15个）：
  ├── mouse_click(x, y, button)
  ├── mouse_move(x, y)
  ├── mouse_drag(start, end)
  ├── mouse_scroll(amount, direction)
  ├── keyboard_type(text)
  ├── keyboard_press(key, modifiers)
  ├── screen_capture(region)
  └── clipboard_get/set()

L1 服务原子（调用外部服务，约25个）：
  ├── ocr_detect(image, model)
  ├── object_detect(image, model)
  ├── element_find(selector, timeout)
  ├── element_get_attribute(element, attr)
  ├── memory_store(data, type, tags)
  ├── memory_retrieve(query, top_k, filters)
  ├── api_call(endpoint, method, params)
  └── log_event(event_type, data, level)

L2 组合原子（由L0+L1组合，约50个）：
  ├── click_element(element) = element_find + mouse_click
  ├── fill_form(field, value) = element_find + click_element + keyboard_type
  ├── wait_for_element(selector) = poll + element_find
  └── scroll_to_element(element) = element_find + mouse_move + mouse_scroll

L3 流程原子（由L2组合，表示业务意图，约30个）：
  ├── login(username, password) = navigate + fill_form + click_element
  ├── submit_form(form_data) = fill_form + click_element + wait_for
  └── handle_error_dialog() = detect_dialog + click_button + log_event

L4 策略原子（由L3组合，表示决策逻辑，约20个）：
  ├── retry_on_failure(strategy, max_retries)
  ├── fallback_to_alternative(primary, backup)
  └── escalate_to_human(condition)

组合子（Combinators，第十三

---

## 📊 执行方案

### Phase 0：原子定义（2周）

#### T001: 定义L1基础原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师/高级开发 |
| 执行方式 | 手动设计 |
| 前置依赖 | 无 |
| 工作量估算 | 0.5周 |
| 风险等级 | 低 |

**执行步骤**:
1. 调研现有系统所有底层操作
2. 定义I/O原子（screen_capture, mouse_click, keyboard_type, ...）
3. 定义查询原子（find_element, wait_for, get_state, ...）
4. 定义存储原子（store_memory, retrieve_context, ...）
5. 编写L1原子接口文档

**验收标准**:
- L1原子列表完成（约20个）
- 接口定义清晰，无歧义
- 评审通过

#### T002: 定义L2复合原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师 |
| 执行方式 | 手动设计 |
| 前置依赖 | T001 |
| 工作量估算 | 0.5周 |
| 风险等级 | 低 |

**执行步骤**:
1. 基于L1原子，定义UI交互原子（click_element, fill_form, scroll_to, ...）
2. 定义验证原子（assert_element_exists, assert_text_contains, ...）
3. 定义组合原子（retry_until, wait_and_click, ...）
4. 编写L2原子接口文档（包含依赖的L1原子）

**验收标准**:
- L2原子列表完成（约50个）
- 每个原子声明依赖的L1原子
- 评审通过

#### T003: 定义L3流程原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师 |
| 执行方式 | 手动设计 |
| 前置依赖 | T002 |
| 工作量估算 | 0.5周 |
| 风险等级 | 中 |

**执行步骤**:
1. 基于L2原子，定义认证流程（login, logout, switch_account, ...）
2. 定义表单流程（submit_form, upload_file, ...）
3. 定义错误处理（handle_error_dialog, retry_on_failure, ...）
4. 编写L3原子接口文档（包含依赖的L2原子和执行流程）

**验收标准**:
- L3原子列表完成（约30个）
- 每个原子声明依赖的L2原子和执行流程
- 评审通过

#### T004: 定义L4策略原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师 |
| 执行方式 | 手动设计 |
| 前置依赖 | T003 |
| 工作量估算 | 0.5周 |
| 风险等级 | 中 |

**执行步骤**:
1. 基于L3原子，定义策略原子（retry_strategy, fallback_strategy, ...）
2. 定义学习原子（analyze_failure, generate_hypothesis, ...）
3. 定义协调原子（parallel_execute, conditional_branch, ...）
4. 编写L4原子接口文档

**验收标准**:
- L4原子列表完成（约20个）
- 每个原子声明依赖的L3原子和策略逻辑
- 评审通过

---

### Phase 1：原子实现（8周）

#### T005: 实现L1基础原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T001 |
| 工作量估算 | 2周 |
| 风险等级 | 低 |

**执行步骤**:
1. 创建原子基础框架（Atom基类、接口定义）
2. 实现I/O原子
3. 实现查询原子
4. 实现存储原子
5. 编写单元测试

**验收标准**:
- 所有L1原子实现完成
- 单元测试覆盖率 > 90%
- 单个原子执行延迟 < 10ms

#### T006: 实现L2复合原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T005 |
| 工作量估算 | 3周 |
| 风险等级 | 中 |

**执行步骤**:
1. 实现UI交互原子
2. 实现验证原子
3. 实现组合原子
4. 编写单元测试

**验收标准**:
- 所有L2原子实现完成
- 单元测试覆盖率 > 85%
- 复合原子正确调用L1原子

#### T007: 实现L3流程原子
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T006 |
| 工作量估算 | 2周 |
| 风险等级 | 中 |

**执行步骤**:
1. 实现认证流程原子
2. 实现表单流程原子
3. 实现错误处理原子
4. 编写单元测试

**验收标准**:
- 所有L3原子实现完成
- 单元测试覆盖率 > 80%
- 流程原子正确调用L2原子

#### T008: 实现L4策略原子
| 属性 | 内容 |
|------|------|
| 优先级 | P1 |
| 推荐执行人 | 高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T007 |
| 工作量估算 | 1周 |
| 风险等级 | 中 |

**执行步骤**:
1. 实现策略原子
2. 实现学习原子
3. 实现协调原子
4. 编写单元测试

**验收标准**:
- 所有L4原子实现完成
- 单元测试覆盖率 > 80%
- 策略原子正确调用L3原子

---

### Phase 2：执行引擎（4周）

#### T009: 实现原子执行引擎
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师/高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T005, T006, T007, T008 |
| 工作量估算 | 2周 |
| 风险等级 | 高 |

**执行步骤**:
1. 实现原子调度器（原子队列、优先级、并发控制）
2. 实现状态追踪器（执行状态、结果收集）
3. 实现异常处理器（重试、回退、升级）
4. 编写集成测试

**验收标准**:
- 原子调度器正常工作
- 状态追踪器完整记录执行状态
- 异常处理器正确处理失败场景
- 集成测试通过

#### T010: 实现执行图引擎
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 架构师/高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T009 |
| 工作量估算 | 2周 |
| 风险等级 | 高 |

**执行步骤**:
1. 实现执行图解析器（解析YAML/JSON执行图定义）
2. 实现依赖解析器（解析原子间依赖关系）
3. 实现执行监控器（执行进度、性能监控）
4. 编写集成测试

**验收标准**:
- 执行图解析器正确解析执行图定义
- 依赖解析器正确处理依赖关系
- 执行监控器完整记录执行过程
- 集成测试通过

---

### Phase 3：意图驱动（6周）

#### T011: 实现意图解析器
| 属性 | 内容 |
|------|------|
| 优先级 | P1 |
| 推荐执行人 | 高级开发/AI工程师 |
| 执行方式 | 手动编码 |
| 前置依赖 | T010 |
| 工作量估算 | 2周 |
| 风险等级 | 高 |

**执行步骤**:
1. 定义意图Schema（intent, constraints, context）
2. 实现NLP意图理解（或规则引擎）
3. 实现约束提取
4. 实现上下文组装
5. 编写单元测试

**验收标准**:
- 意图解析器正确解析意图声明
- 约束提取准确
- 单元测试通过率 > 80%

#### T012: 实现执行图生成器
| 属性 | 内容 |
|------|------|
| 优先级 | P1 |
| 推荐执行人 | 架构师/AI工程师 |
| 执行方式 | 手动编码 |
| 前置依赖 | T010, T011 |
| 工作量估算 | 2周 |
| 风险等级 | 高 |

**执行步骤**:
1. 实现路径搜索算法（A*/MCTS或规则+模板）
2. 实现约束求解器
3. 实现依赖推断器
4. 编写集成测试

**验收标准**:
- 执行图生成器正确生成执行图
- 首次执行准确率 > 70%
- 集成测试通过

#### T013: 实现知识库系统
| 属性 | 内容 |
|------|------|
| 优先级 | P1 |
| 推荐执行人 | 高级开发 |
| 执行方式 | 手动编码 |
| 前置依赖 | T012 |
| 工作量估算 | 1周 |
| 风险等级 | 中 |

**执行步骤**:
1. 设计知识库Schema（历史执行图、成功路径、失败模式）
2. 实现知识存储和检索
3. 实现知识更新机制
4. 编写单元测试

**验收标准**:
- 知识库正确存储和检索执行数据
- 知识更新机制正常工作
- 单元测试通过

#### T014: 实现学习器
| 属性 | 内容 |
|------|------|
| 优先级 | P2 |
| 推荐执行人 | AI工程师 |
| 执行方式 | 手动编码 |
| 前置依赖 | T013 |
| 工作量估算 | 1周 |
| 风险等级 | 高 |

**执行步骤**:
1. 实现执行结果记录
2. 实现路径优化算法
3. 实现新知识入库
4. 编写单元测试

**验收标准**:
- 学习器正确记录和优化执行路径
- 知识库持续改进
- 单元测试通过

---

### Phase 4：迁移与验证（4周）

#### T015: 现有功能迁移
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 开发团队 |
| 执行方式 | 手动编码 |
| 前置依赖 | T010, T011 |
| 工作量估算 | 2周 |
| 风险等级 | 高 |

**执行步骤**:
1. 识别现有功能模块
2. 将现有功能迁移为原子组合或执行图
3. 验证迁移后功能正确性
4. 编写迁移文档

**验收标准**:
- 100%现有功能迁移完成
- 迁移后功能与原功能一致
- 迁移文档完整

#### T016: 性能基准测试
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 测试工程师 |
| 执行方式 | 自动化测试 |
| 前置依赖 | T015 |
| 工作量估算 | 1周 |
| 风险等级 | 中 |

**执行步骤**:
1. 设计性能测试场景
2. 执行性能基准测试
3. 对比新旧系统性能
4. 编写性能测试报告

**验收标准**:
- 原子化系统性能不低于原系统（延迟<20%差距）
- 性能测试报告完整

#### T017: 用户验证
| 属性 | 内容 |
|------|------|
| 优先级 | P0 |
| 推荐执行人 | 开发团队/用户 |
| 执行方式 | 手动测试 |
| 前置依赖 | T016 |
| 工作量估算 | 1周 |
| 风险等级 | 中 |

**执行步骤**:
1. 邀请用户测试原子化系统
2. 收集用户反馈
3. 修复问题
4. 编写用户验证报告

**验收标准**:
- 用户满意度 > 80%
- 用户验证报告完整

---

## 📅 执行顺序

| 顺序 | 任务ID | 任务名称 | 阶段 | 排序原因 |
|------|--------|----------|------|----------|
| 1 | T001 | 定义L1基础原子 | Phase 0 | 原子定义基础 |
| 2 | T002 | 定义L2复合原子 | Phase 0 | 依赖L1定义 |
| 3 | T003 | 定义L3流程原子 | Phase 0 | 依赖L2定义 |
| 4 | T004 | 定义L4策略原子 | Phase 0 | 依赖L3定义 |
| 5 | T005 | 实现L1基础原子 | Phase 1 | 原子实现基础 |
| 6 | T006 | 实现L2复合原子 | Phase 1 | 依赖L1实现 |
| 7 | T007 | 实现L3流程原子 | Phase 1 | 依赖L2实现 |
| 8 | T008 | 实现L4策略原子 | Phase 1 | 依赖L3实现 |
| 9 | T009 | 实现原子执行引擎 | Phase 2 | 依赖所有原子实现 |
| 10 | T010 | 实现执行图引擎 | Phase 2 | 依赖原子执行引擎 |
| 11 | T011 | 实现意图解析器 | Phase 3 | 依赖执行图引擎 |
| 12 | T012 | 实现执行图生成器 | Phase 3 | 依赖执行图引擎和意图解析器 |
| 13 | T013 | 实现知识库系统 | Phase 3 | 依赖执行图生成器 |
| 14 | T014 | 实现学习器 | Phase 3 | 依赖知识库系统 |
| 15 | T015 | 现有功能迁移 | Phase 4 | 依赖执行引擎和意图解析器 |
| 16 | T016 | 性能基准测试 | Phase 4 | 依赖功能迁移 |
| 17 | T017 | 用户验证 | Phase 4 | 依赖性能测试 |

---

## ⚠️ 风险评估

| 风险ID | 描述 | 概率 | 影响 | 缓解措施 |
|--------|------|------|------|----------|
| R001 | 原子粒度失控（太多或太少） | 高 | 高 | 分层定义，每层限制原子数量 |
| R002 | 编排复杂度爆炸 | 高 | 高 | L4策略原子限制复杂度，预定义常见流程 |
| R003 | 冷启动问题（无历史路径时如何生成执行图） | 高 | 中 | 预定义流程模板，人工审核初始执行图 |
| R004 | 意图歧义（同一意图有多种执行方式） | 中 | 中 | 意图声明增加约束条件，知识库记录偏好 |
| R005 | 调试困难（自动生成执行图出bug难定位） | 高 | 中 | 执行图可视化，分层调试，原子级日志 |
| R006 | 安全性（自动生成执行图可能执行危险操作） | 中 | 高 | 安全规则约束，人类审批危险操作 |
| R007 | 性能下降（原子调用链路增加延迟） | 中 | 高 | 原子优化，并行执行，缓存常用路径 |

---

## 🔄 回滚方案

| 回滚点 | 触发条件 | 回滚操作 | 数据影响 |
|--------|---------|---------|---------|
| Phase 0完成后 | 原子接口设计评审不通过 | 重新设计原子接口 | 无（仅文档） |
| Phase 1完成后 | 原子实现性能不达标（延迟>50ms） | 优化原子实现 | 无（可重新实现） |
| Phase 2完成后 | 执行引擎不稳定（72小时内异常>3次） | 修复稳定性问题 | 无（可修复） |
| Phase 3完成后 | 意图驱动准确率<50% | 增强知识库，调整算法 | 无（可调整） |
| Phase 4完成后 | 迁移后功能不一致或性能下降>20% | 回滚到维度化架构 | 保留迁移数据 |

---

## 🧪 测试策略

| 测试类型 | 覆盖范围 | 工具 | 频率 | 目标 |
|---------|---------|------|------|------|
| 单元测试 | 每个原子 | pytest | 每次提交 | L1>90%, L2>85%, L3>80%, L4>80% |
| 集成测试 | 原子组合、执行图 | pytest + mock | 每日 | 执行图完整验证 |
| 性能测试 | 原子延迟、执行图吞吐 | locust/自定义脚本 | 每周 | L1延迟<10ms, 整体<20%差距 |
| 端到端测试 | 意图→执行图→执行结果 | 自动化测试脚本 | 每周 | 完整流程无异常 |
| 回归测试 | 现有功能迁移验证 | 现有测试用例 | 每次迁移前 | 100%通过 |

---

## 🎯 里程碑

| 里程碑 | 完成时间 | 交付物 | 验收标准 |
|--------|---------|--------|---------|
| M0: 原子清 | 第2周 | L1-L4原子接口文档 | 1. 原子列表完成（120个）；2. 接口定义清晰；3. 评审通过 |
| M1: 原子完 | 第10周 | L1-L4原子实现 | 1. 单元测试达标；2. 原子延迟达标；3. 集成测试通过 |
| M2: 引擎成 | 第14周 | 原子执行引擎+执行图引擎 | 1. 72小时稳定运行；2. 执行图正确解析执行；3. 集成测试通过 |
| M3: 意图通 | 第20周 | 意图解析器+执行图生成器+知识库 | 1. 意图解析准确率>80%；2. 首次执行图准确率>70%；3. 知识库正常工作 |
| M4: 迁移成 | 第24周 | 完整原子化系统 | 1. 100%功能迁移；2. 性能达标；3. 用户满意度>80% |

---

## 📊 工作量总览

| 阶段 | 任务数 | 工作量估算 | 累计时间 | 关键交付物 |
|------|--------|-----------|---------|-----------|
| Phase 0: 原子定义 | 4 | 2周 | 2周 | L1-L4原子接口文档 |
| Phase 1: 原子实现 | 4 | 8周 | 10周 | L1-L4原子实现 |
| Phase 2: 执行引擎 | 2 | 4周 | 14周 | 原子执行引擎+执行图引擎 |
| Phase 3: 意图驱动 | 4 | 6周 | 20周 | 意图驱动层完整实现 |
| Phase 4: 迁移验证 | 3 | 4周 | 24周 | 完整原子化系统 |

**总工作量**: 约24周（1人全职）/ 约12周（2人并行）

---

## 💡 建议

### 立即执行项
- [ ] 启动T001 L1基础原子定义
- [ ] 组织团队进行原子化架构培训
- [ ] 建立原子接口设计规范

### 快速见效项
- [ ] T005 L1基础原子实现（2周，低风险，验证原子化可行性）
- [ ] T009 原子执行引擎（2周，核心基础设施）
- [ ] T015 现有功能迁移（2周，验证原子化效果）

### 长期改进项
- [ ] 意图驱动层完善（NLP理解、强化学习优化）
- [ ] 知识库自学习优化
- [ ] 执行图生成算法优化（从规则到AI）
- [ ] 多Agent协作支持

---

## 📝 附录

### 原子接口规范（第十二轮修订：强类型接口，Pydantic校验）

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, validator
import time


class SecurityLevel(Enum):
    """原子安全级别"""
    READ_ONLY = "read_only"      # 只读操作，无风险
    WRITE = "write"             # 写入操作，低风险
    DANGEROUS = "dangerous"     # 危险操作，需要审批


class AtomResult(BaseModel):
    """原子执行结果（强类型）"""
    success: bool
    output: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Atom(ABC):
    """原子基类（强类型接口）"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """原子名称"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """原子版本"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """原子描述"""
        pass
    
    @property
    @abstractmethod
    def security_level(self) -> SecurityLevel:
        """原子安全级别"""
        pass
    
    @property
    def dependencies(self) -> List[str]:
        """依赖的原子列表（L1为空）"""
        return []
    
    @abstractmethod
    def execute(self, **kwargs) -> AtomResult:
        """执行原子（子类使用强类型参数）"""
        pass
    
    def validate_params(self, **kwargs) -> bool:
        """验证参数（子类实现具体校验逻辑）"""
        return True
    
    def pre_execute(self, **kwargs) -> bool:
        """执行前钩子（安全检查、日志等）"""
        return True
    
    def post_execute(self, result: AtomResult) -> AtomResult:
        """执行后钩子（审计、指标收集等）"""
        return result


# === L1原子示例：强类型接口 ===

class MouseButton(Enum):
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"


class ClickParams(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    button: MouseButton = MouseButton.LEFT


class ClickResult(BaseModel):
    success: bool
    x: int
    y: int
    button: MouseButton
    execution_time: float = 0.0


class MouseClickAtom(Atom):
    @property
    def name(self) -> str:
        return "mouse_click"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def description(self) -> str:
        return "鼠标点击指定坐标"
    
    @property
    def security_level(self) -> SecurityLevel:
        return SecurityLevel.DANGEROUS
    
    def execute(self, x: int, y: int, button: MouseButton = MouseButton.LEFT) -> ClickResult:
        start_time = time.time()
        params = ClickParams(x=x, y=y, button=button)  # 自动校验参数
        # 执行点击逻辑
        execution_time = time.time() - start_time
        return ClickResult(success=True, x=x, y=y, button=button, execution_time=execution_time)
```

### L1基础原子清单（系统性推导，操作树方法）

**推导方法**：操作树（Operation Tree）
1. 列出所有用户可执行的操作（输入）
2. 列出所有系统可提供的查询（感知）
3. 列出所有系统可执行的存储（记忆）
4. 去重、合并、分层

#### 输入操作（Input Operations）

| 原子名称 | 描述 | 输入参数 | 输出 | 安全级别 |
|---------|------|---------|------|---------|
| mouse_click | 鼠标点击 | x: int, y: int, button: MouseButton | ClickResult | 危险 |
| mouse_move | 鼠标移动 | x: int, y: int | MoveResult | 只读 |
| mouse_drag | 鼠标拖拽 | start: Point, end: Point, duration: float | DragResult | 危险 |
| mouse_scroll | 鼠标滚动 | amount: int, direction: ScrollDirection | ScrollResult | 只读 |
| mouse_hover | 鼠标悬停 | x: int, y: int, duration: float | HoverResult | 只读 |
| keyboard_type | 键盘输入文本 | text: str | TypeResult | 危险 |
| keyboard_press | 按键/组合键 | key: str, modifiers: List[str] | PressResult | 危险 |
| keyboard_release | 释放按键 | key: str | ReleaseResult | 只读 |
| clipboard_get | 获取剪贴板内容 | - | ClipboardContent | 只读 |
| clipboard_set | 设置剪贴板内容 | content: str | success: bool | 只读 |

#### 感知操作（Perception Operations）

| 原子名称 | 描述 | 输入参数 | 输出 | 安全级别 |
|---------|------|---------|------|---------|
| screen_capture | 屏幕截图 | region: Optional[Rect] | Image | 只读 |
| element_find | 查找元素 | selector: str, timeout: float | Optional[Element] | 只读 |
| element_find_all | 查找所有匹配元素 | selector: str | List[Element] | 只读 |
| element_get_attribute | 获取元素属性 | element: Element, attr: str | Optional[str] | 只读 |
| element_get_text | 获取元素文本 | element: Element | str | 只读 |
| element_is_visible | 检查元素是否可见 | element: Element | bool | 只读 |
| element_is_enabled | 检查元素是否可用 | element: Element | bool | 只读 |
| state_get | 获取状态值 | key: str | Any | 只读 |
| state_has | 检查状态是否存在 | key: str | bool | 只读 |
| ocr_detect | OCR文字检测 | image: Image, region: Optional[Rect] | List[TextBlock] | 只读 |
| object_detect | 目标检测 | image: Image, model: str | List[DetectedObject] | 只读 |

#### 存储操作（Memory Operations）

| 原子名称 | 描述 | 输入参数 | 输出 | 安全级别 |
|---------|------|---------|------|---------|
| memory_store | 存储记忆数据 | data: Dict, memory_type: MemoryType, tags: List[str] | memory_id: str | 只读 |
| memory_retrieve | 检索记忆数据 | query: str, top_k: int, filters: Dict | List[MemoryItem] | 只读 |
| memory_delete | 删除记忆数据 | memory_id: str | success: bool | 危险 |
| context_get | 获取上下文 | key: str | Any | 只读 |
| context_set | 设置上下文 | key: str, value: Any | success: bool | 只读 |
| log_event | 记录事件 | event_type: str, data: Dict, level: LogLevel | event_id: str | 只读 |
| api_call | 调用外部API | endpoint: str, method: str, params: Dict, headers: Dict | Response | 危险 |

#### 控制操作（Control Operations）

| 原子名称 | 描述 | 输入参数 | 输出 | 安全级别 |
|---------|------|---------|------|---------|
| wait_duration | 等待指定时间 | duration: float | success: bool | 只读 |
| wait_condition | 等待条件满足 | condition: Callable, timeout: float, poll_interval: float | success: bool | 只读 |
| condition_check | 检查条件 | condition: Callable | bool | 只读 |
| loop_execute | 循环执行 | body: Atom, condition: Callable, max_iterations: int | LoopResult | 继承body |
| branch_execute | 条件分支 | condition: Callable, then: Atom, else: Optional[Atom] | BranchResult | 继承分支 |
| parallel_execute | 并行执行 | atoms: List[Atom], max_concurrent: int | ParallelResult | 继承atoms |
| retry_execute | 重试执行 | atom: Atom, max_retries: int, backoff: float | RetryResult | 继承atom |

### 关键决策记录

| 决策ID | 决策内容 | 决策依据 | 决策时间 |
|--------|---------|---------|---------|
| D001 | 采用分层原子而非平面原子库 | 控制复杂度，避免组合爆炸 | 2026-04-19 |
| D002 | L1原子直接操作硬件/API | 最小抽象，最大化性能 | 2026-04-19 |
| D003 | 意图驱动采用渐进式实施 | 冷启动问题需要预定义流程 | 2026-04-19 |
| D004 | 执行图引擎支持YAML/JSON声明式 | 人类可读，便于调试 | 2026-04-19 |
| D005 | 原子接口标准化，支持热替换 | 灵活扩展，向后兼容 | 2026-04-19 |

---

## 📌 版本历史

| 版本 | 日期 | 变更内容 | 变更人 |
|------|------|---------|--------|
| v1.0 | 2026-04-19 | 初始版本，基于DCALL十一轮探讨报告 | AI Assistant |
| v1.1 | 2026-04-19 | 第十二轮补充：L1原子系统性推导（操作树方法）、强类型接口（Pydantic校验）、安全级别定义、原子注册机制、测试框架、安全沙箱、知识库Schema | AI Assistant |
| v1.2 | 2026-04-19 | 第十三轮补充：L0-L4五层架构重构、组合子概念分离、原子版本管理、调试工具框架、安全检查异步化优化 | AI Assistant |

---

## 🔧 原子基础设施（第十二轮补充）

### 原子注册与发现机制（DC2补充）

**问题**：120+原子时，开发者如何查找和使用？

```python
class AtomRegistry:
    """原子注册表"""
    
    def __init__(self):
        self._atoms: Dict[str, Atom] = {}
        self._metadata: Dict[str, AtomMetadata] = {}
    
    def register(self, atom: Atom, metadata: AtomMetadata):
        """注册原子"""
        self._atoms[atom.name] = atom
        self._metadata[atom.name] = metadata
    
    def get(self, name: str) -> Optional[Atom]:
        """获取原子"""
        return self._atoms.get(name)
    
    def search(self, query: str, tags: List[str] = None, 
               security_level: SecurityLevel = None) -> List[AtomInfo]:
        """搜索原子（按名称、标签、安全级别）"""
        results = []
        for name, meta in self._metadata.items():
            if query.lower() in name.lower() or query.lower() in meta.description.lower():
                if tags and not any(tag in meta.tags for tag in tags):
                    continue
                if security_level and meta.security_level != security_level:
                    continue
                results.append(AtomInfo(name=name, metadata=meta))
        return results
    
    def list_all(self) -> Dict[str, AtomMetadata]:
        """列出所有原子"""
        return self._metadata.copy()


@dataclass
class AtomMetadata:
    """原子元数据（用于搜索和文档生成）"""
    name: str
    version: str
    description: str
    tags: List[str]
    security_level: SecurityLevel
    input_schema: Dict  # JSON Schema描述输入参数
    output_schema: Dict  # JSON Schema描述输出
    dependencies: List[str]
    examples: List[str]
    created_at: str
    updated_at: str
```

**自动文档生成**：
```yaml
# 原子文档示例（自动生成）
atom: mouse_click
version: 1.0.0
description: 鼠标点击指定坐标
security_level: dangerous
input:
  x: {type: integer, minimum: 0, description: X坐标}
  y: {type: integer, minimum: 0, description: Y坐标}
  button: {type: string, enum: [left, right, middle], default: left}
output:
  success: {type: boolean}
  x: {type: integer}
  y: {type: integer}
  button: {type: string}
  execution_time: {type: number}
examples:
  - "mouse_click(x=100, y=200)  # 左键点击(100,200)"
  - "mouse_click(x=100, y=200, button='right')  # 右键点击"
dependencies: []
```

---

### 原子测试框架（DC2补充）

```python
import pytest
from unittest.mock import Mock, patch


class AtomTestBase:
    """原子测试基类"""
    
    @pytest.fixture
    def atom(self):
        """子类实现，返回待测试原子"""
        raise NotImplementedError
    
    def test_execute_success(self):
        """测试原子执行成功场景"""
        result = self.atom.execute(**self.valid_params())
        assert result.success is True
        assert result.error is None
    
    def test_execute_invalid_params(self):
        """测试原子参数校验"""
        with pytest.raises(ValueError):
            self.atom.execute(**self.invalid_params())
    
    def test_execute_performance(self):
        """测试原子执行性能"""
        start = time.time()
        self.atom.execute(**self.valid_params())
        elapsed = time.time() - start
        assert elapsed < self.max_execution_time()
    
    def test_execute_security(self):
        """测试原子安全检查"""
        if self.atom.security_level == SecurityLevel.DANGEROUS:
            assert self.atom.pre_execute(**self.valid_params()) is True
            # 验证审计日志记录
    
    def valid_params(self) -> Dict:
        """子类实现，返回有效参数"""
        raise NotImplementedError
    
    def invalid_params(self) -> Dict:
        """子类实现，返回无效参数"""
        raise NotImplementedError
    
    def max_execution_time(self) -> float:
        """子类实现，返回最大执行时间"""
        return 0.01  # 默认10ms


# L1原子测试示例
class TestMouseClickAtom(AtomTestBase):
    @pytest.fixture
    def atom(self):
        return MouseClickAtom()
    
    def valid_params(self):
        return {"x": 100, "y": 200}
    
    def invalid_params(self):
        return {"x": -1, "y": 200}  # x为负数
    
    def max_execution_time(self):
        return 0.01  # 10ms
    
    @patch('platform.mouse.click')
    def test_execute_calls_platform_api(self, mock_click):
        """测试原子调用底层平台API"""
        atom = MouseClickAtom()
        result = atom.execute(x=100, y=200)
        mock_click.assert_called_once_with(100, 200, MouseButton.LEFT)
```

---

### 原子安全沙箱（DC2补充）

```python
class AtomSecuritySandbox:
    """原子安全沙箱"""
    
    def __init__(self, security_policy: SecurityPolicy):
        self.security_policy = security_policy
        self.audit_log: List[AuditEntry] = []
    
    def pre_execute_check(self, atom: Atom, params: Dict) -> SecurityCheckResult:
        """执行前安全检查"""
        # 1. 检查原子安全级别
        if atom.security_level == SecurityLevel.DANGEROUS:
            if not self.security_policy.allow_dangerous:
                return SecurityCheckResult(
                    allowed=False,
                    reason="Dangerous atoms are not allowed"
                )
            
            # 2. 检查危险参数
            if self._has_dangerous_params(atom, params):
                return SecurityCheckResult(
                    allowed=False,
                    reason="Dangerous parameters detected",
                    requires_approval=True
                )
        
        # 3. 检查执行频率限制
        if not self._check_rate_limit(atom.name):
            return SecurityCheckResult(
                allowed=False,
                reason="Rate limit exceeded"
            )
        
        return SecurityCheckResult(allowed=True)
    
    def post_execute_audit(self, atom: Atom, result: AtomResult):
        """执行后审计"""
        entry = AuditEntry(
            atom_name=atom.name,
            params=redact_sensitive_data(result.metadata.get('params')),
            result_summary=summary(result),
            timestamp=datetime.now(),
            security_level=atom.security_level
        )
        self.audit_log.append(entry)
        
        # 如果执行失败且是危险操作，触发告警
        if not result.success and atom.security_level == SecurityLevel.DANGEROUS:
            self._trigger_alert(entry)
    
    def _has_dangerous_params(self, atom: Atom, params: Dict) -> bool:
        """检查是否包含危险参数"""
        dangerous_patterns = [
            r"rm\s+-rf",  # 删除命令
            r"sudo\s+",   # 提权命令
            r"http://[^l]", # 非localhost的HTTP
        ]
        for pattern in dangerous_patterns:
            for value in params.values():
                if isinstance(value, str) and re.search(pattern, value):
                    return True
        return False


@dataclass
class SecurityPolicy:
    """安全策略"""
    allow_read_only: bool = True
    allow_write: bool = True
    allow_dangerous: bool = False  # 默认不允许危险操作
    require_approval_for_dangerous: bool = True
    max_execution_rate: Dict[str, int] = None  # 原子执行频率限制


@dataclass
class AuditEntry:
    """审计日志条目"""
    atom_name: str
    params: Dict
    result_summary: str
    timestamp: datetime
    security_level: SecurityLevel
    approved_by: Optional[str] = None
```

---

### 知识库Schema设计（DC1补充）

```yaml
# 知识库Schema
knowledge_base:
  # 历史执行图
  execution_graphs:
    - graph_id: str
      intent: Intent          # 意图声明
      graph: ExecutionGraph   # 执行图
      result: ExecutionResult # 执行结果
      created_at: datetime
      execution_time: float
      success: bool
  
  # 成功路径
  success_patterns:
    - pattern_id: str
      intent_template: str    # 意图模板
      graph_template: ExecutionGraph  # 执行图模板
      success_rate: float     # 成功率
      avg_execution_time: float
      usage_count: int
      last_used: datetime
  
  # 失败模式
  failure_patterns:
    - failure_id: str
      intent: Intent
      graph: ExecutionGraph
      failure_reason: str     # 失败原因
      failure_type: str       # 失败类型（超时/元素未找到/权限不足等）
      occurred_at: datetime
      occurrence_count: int
      suggested_fix: Optional[str]
  
  # 原子性能数据
  atom_performance:
    - atom_name: str
      avg_execution_time: float
      p99_execution_time: float
      failure_rate: float
      total_executions: int
      last_updated: datetime
  
  # 用户偏好
  user_preferences:
    - user_id: str
      preferred_patterns: List[str]  # 偏好的执行模式
      avoided_patterns: List[str]    # 避免的执行模式
      custom_constraints: Dict       # 自定义约束
```

---

## ⚠️ 第十二轮新增风险

| 风险ID | 描述 | 概率 | 影响 | 缓解措施 |
|--------|------|------|------|----------|
| R008 | 原子清单遗漏关键操作 | 高 | 高 | 操作树系统性推导 + 用户反馈补充 |
| R009 | 接口类型过于复杂导致开发效率下降 | 中 | 中 | 提供代码生成工具，自动生成原子模板 |
| R010 | 安全沙箱过度限制导致功能不可用 | 中 | 高 | 分级安全策略，支持运行时调整 |
| R011 | 原子注册表成为性能瓶颈 | 低 | 中 | 缓存热门原子，懒加载冷门原子 |
| R012 | 知识库数据膨胀导致检索变慢 | 中 | 中 | 数据归档、索引优化、定期清理 |

---

## 📋 第十二轮新增任务

| 任务ID | 任务名称 | 阶段 | 工作量 | 优先级 |
|--------|---------|------|--------|--------|
| T018 | 实现原子注册与发现机制 | Phase 2 | 1周 | P0 |
| T019 | 实现原子测试框架 | Phase 1 | 1周 | P0 |
| T020 | 实现原子安全沙箱 | Phase 2 | 1.5周 | P0 |
| T021 | 知识库Schema实现 | Phase 3 | 1周 | P1 |
| T021 | 知识库Schema实现 | Phase 3 | 1周 | P1 |

---

## 🔧 第十四轮补充（真实探讨成果）

### MVP原子收敛策略（DC1提议，DC3裁决通过）

**问题**：140个原子超出MVP阶段维护能力

**方案**：分阶段实施，MVP只实现关键路径上的40个原子

| 阶段 | 原子数量 | L0 | L1 | L2 | L3 | L4 | 目标 |
|------|---------|----|----|----|----|----|-----|
| MVP（Phase 0-1） | 40个 | 10 | 10 | 12 | 6 | 2 | 验证核心循环（感知→决策→行动） |
| 扩展（Phase 2-3） | 80个 | 15 | 20 | 25 | 15 | 5 | 支持完整Inner/Middle Loop |
| 完整（Phase 4+） | 140个 | 15 | 25 | 50 | 30 | 20 | 支持全功能+意图驱动 |

**MVP 40个关键原子清单**：

```
L0 硬件原子（10个）：
  ├── mouse_click, mouse_move, mouse_drag
  ├── keyboard_type, keyboard_press
  ├── screen_capture
  ├── wait_duration
  └── clipboard_get, clipboard_set

L1 服务原子（10个）：
  ├── element_find, element_find_all
  ├── element_get_attribute, element_get_text
  ├── element_is_visible
  ├── ocr_detect
  ├── memory_store, memory_retrieve
  └── log_event

L2 组合原子（12个）：
  ├── click_element, fill_form
  ├── wait_for_element, scroll_to_element
  ├── verify_element_visible
  ├── find_and_click, find_and_type
  └── retry_until_success, poll_for_condition

L3 流程原子（6个）：
  ├── login, logout
  ├── submit_form
  ├── handle_error_dialog
  └── navigate_and_wait

L4 策略原子（2个）：
  ├── retry_on_failure
  └── fallback_to_alternative
```

---

### 执行图数据结构定义（DC2提议，DC1质疑后完善）

```python
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class NodeType(Enum):
    """执行图节点类型"""
    ATOM = "atom"              # 原子执行节点
    SEQUENCE = "sequence"      # 顺序组合
    PARALLEL = "parallel"      # 并行组合
    CONDITIONAL = "conditional" # 条件分支
    LOOP = "loop"              # 循环
    RETRY = "retry"            # 重试


class EdgeType(Enum):
    """执行图边类型"""
    DATA_FLOW = "data_flow"    # 数据流（输出→输入）
    CONTROL_FLOW = "control_flow"  # 控制流（执行顺序）
    CONDITION = "condition"    # 条件边


class ExecutionGraphNode(BaseModel):
    """执行图节点"""
    node_id: str
    node_type: NodeType
    atom_name: Optional[str] = None  # 仅ATOM类型需要
    params: Dict[str, Any] = Field(default_factory=dict)
    children: List[str] = Field(default_factory=list)  # 子节点ID
    condition: Optional[str] = None  # 条件表达式（CONDITIONAL/LOOP类型）
    max_retries: Optional[int] = None  # 重试次数（RETRY类型）
    max_iterations: Optional[int] = None  # 最大循环次数（LOOP类型）
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecutionGraph(BaseModel):
    """执行图"""
    graph_id: str
    name: str
    description: str
    intent: Optional[str] = None  # 关联的意图
    nodes: Dict[str, ExecutionGraphNode]  # 节点ID→节点
    root_node_id: str  # 根节点ID
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    output_schema: Dict[str, Any] = Field(default_factory=dict)
    version: str = "1.0.0"
    metadata: Dict[str, Any] = Field(default_factory=dict)
```

**执行图示例（YAML声明式）**：

```yaml
graph_id: "login_flow"
name: "登录流程"
description: "导航到登录页面，填写表单，点击登录"
intent: "login_system"
root_node_id: "seq_1"
nodes:
  seq_1:
    node_type: sequence
    children: ["navigate_1", "seq_2", "wait_1"]
  
  navigate_1:
    node_type: atom
    atom_name: navigate
    params:
      url: "https://example.com/login"
  
  seq_2:
    node_type: sequence
    children: ["fill_username", "fill_password"]
  
  fill_username:
    node_type: atom
    atom_name: fill_form
    params:
      field: "username"
      value: "{username}"
  
  fill_password:
    node_type: atom
    atom_name: fill_form
    params:
      field: "password"
      value: "{password}"
  
  wait_1:
    node_type: atom
    atom_name: wait_for
    params:
      condition: "dashboard_loaded"
      timeout: 10
```

---

### 组合子类型检查器（DC1提议，DC3裁决通过）

```python
class TypeChecker:
    """组合子类型检查器"""
    
    def __init__(self, registry: AtomRegistry):
        self.registry = registry
        self._type_map: Dict[str, TypeSignature] = {}
    
    def register_type(self, atom_name: str, signature: TypeSignature):
        """注册原子类型签名"""
        self._type_map[atom_name] = signature
    
    def validate_graph(self, graph: ExecutionGraph) -> TypeCheckResult:
        """验证执行图类型正确性"""
        errors = []
        
        for node_id, node in graph.nodes.items():
            if node.node_type == NodeType.ATOM:
                # 检查原子参数类型
                atom = self.registry.get(node.atom_name)
                if not atom:
                    errors.append(f"Atom '{node.atom_name}' not found")
                    continue
                
                signature = self._type_map.get(node.atom_name)
                if signature:
                    param_errors = self._validate_params(node.params, signature.input_types)
                    errors.extend(param_errors)
                
                # 检查数据流类型匹配
                data_flow_errors = self._check_data_flow_types(node_id, node, graph)
                errors.extend(data_flow_errors)
        
        return TypeCheckResult(
            valid=len(errors) == 0,
            errors=errors
        )
    
    def _check_data_flow_types(self, node_id: str, node: ExecutionGraphNode, 
                                graph: ExecutionGraph) -> List[str]:
        """检查数据流类型匹配"""
        errors = []
        output_type = self._get_output_type(node)
        
        for child_id in node.children:
            child = graph.nodes.get(child_id)
            if child and child.node_type == NodeType.ATOM:
                input_type = self._get_input_type(child)
                if output_type and input_type and output_type != input_type:
                    errors.append(
                        f"Type mismatch: {node.atom_name} outputs {output_type}, "
                        f"but {child.atom_name} expects {input_type}"
                    )
        
        return errors


@dataclass
class TypeSignature:
    """原子类型签名"""
    input_types: Dict[str, str]  # 参数名→类型
    output_type: str  # 输出类型


@dataclass
class TypeCheckResult:
    """类型检查结果"""
    valid: bool
    errors: List[str]
```

---

### 意图模板管理策略（DC1/DC2讨论，DC3裁决）

**初期方案**：人工编写模板 + YAML定义

**长期方案**：AI自动生成 + 人工审核

```yaml
# 意图模板定义（人工编写，初期）
intent_templates:
  - template_id: "login_system"
    patterns:  # 多个模式匹配同一意图
      - "登录{system}"
      - "进入{system}系统"
      - "打开{system}登录页"
    intent: "login"
    slots:
      system:
        type: string
        required: false
        default: "default"
    execution_graph_ref: "login_flow"  # 引用预定义执行图
    priority: 100  # 优先级，数字越大优先级越高

  - template_id: "submit_form"
    patterns:
      - "提交表单"
      - "填写并提交{form_name}"
    intent: "submit_form"
    slots:
      form_name:
        type: string
        required: false
    execution_graph_ref: "submit_form_flow"
    priority: 90

# 模板冲突解决规则：
# 1. 优先匹配更具体的模式（模式长度更长）
# 2. 如果模式相同，按priority排序
# 3. 如果priority相同，按template_id字母排序
```

---

## ⚠️ 第十四轮新增风险

| 风险ID | 描述 | 概率 | 影响 | 缓解措施 |
|--------|------|------|------|----------|
| R013 | MVP原子选择错误（遗漏关键原子） | 中 | 高 | 基于现有功能反向推导，确保覆盖核心路径 |
| R014 | 执行图YAML声明式无法表达复杂逻辑 | 高 | 中 | 支持"自定义代码节点"作为escape hatch |
| R015 | 意图模板冲突导致解析错误 | 中 | 中 | 模板优先级+模式特异性规则 |

---

## 🔧 第十五轮补充（真实探讨成果）

### MVP原子选择依据（DC1提议，DC3裁决通过）

**方法**：基于现有PROME代码统计，按调用频率排序

```python
# 原子发现脚本（伪代码）
def discover_atoms_from_code(codebase_path):
    """从现有代码中发现原子候选"""
    operations = []
    
    # 扫描所有.py文件
    for file in glob(f"{codebase_path}/**/*.py"):
        # 提取所有函数调用
        calls = extract_function_calls(file)
        for call in calls:
            # 分类：I/O操作、查询操作、存储操作
            category = classify_operation(call)
            if category in ["io", "query", "storage"]:
                operations.append({
                    "name": call.function_name,
                    "file": file,
                    "call_count": call.frequency,
                    "category": category
                })
    
    # 按调用频率排序
    operations.sort(key=lambda x: x["call_count"], reverse=True)
    return operations

# 预期输出示例：
# 1. mouse_click (45次调用) → L0
# 2. screen_capture (38次) → L0
# 3. element_find (35次) → L1
# 4. keyboard_type (30次) → L0
# 5. memory_retrieve (28次) → L1
# ...
# 取Top 40作为MVP原子
```

**MVP选择原则**：
1. 覆盖核心循环（感知→决策→行动→日志）
2. 调用频率Top 40
3. 每个层级最小可用数量（L0≥8, L1≥8, L2≥8, L3≥4, L4≥2）

---

### 数据流变量引用语法（DC1提议，DC3裁决通过）

**执行图中原子间数据传递采用 `${node_id.output}` 语法**：

```yaml
graph_id: "ocr_and_find_element"
name: "OCR识别并查找元素"
root_node_id: "seq_1"
nodes:
  seq_1:
    node_type: sequence
    children: ["capture_1", "ocr_1", "filter_1"]
  
  capture_1:
    node_type: atom
    atom_name: screen_capture
    params:
      region: null
    output_var: "screenshot"  # 显式声明输出变量名
  
  ocr_1:
    node_type: atom
    atom_name: ocr_detect
    params:
      image: "${capture_1.output}"  # 引用上一个节点的输出
      model: "paddle_ocr"
    output_var: "text_blocks"
  
  filter_1:
    node_type: atom
    atom_name: filter_elements
    params:
      elements: "${ocr_1.output}"  # 引用OCR的输出
      predicate: "text.contains('登录')"
    output_var: "filtered_texts"
```

**变量引用规则**：
1. `${node_id.output}` 引用节点的完整输出
2. `${node_id.output.field}` 引用输出的某个字段（如 `${ocr_1.output.text_blocks}`）
3. 如果引用不存在的变量，类型检查器在编译时报错
4. 运行时变量不存在，执行失败并返回明确错误

---

### 错误处理子图（DC2提议，DC3裁决通过）

**不仅仅是RETRY节点，而是完整的错误处理子图机制**：

```yaml
graph_id: "login_with_error_handling"
name: "登录流程（带错误处理）"
root_node_id: "main_seq"
nodes:
  main_seq:
    node_type: sequence
    children: ["navigate_1", "fill_form_seq", "click_login", "wait_dashboard"]
    on_error: "error_handler"  # 错误处理子图引用
  
  fill_form_seq:
    node_type: sequence
    children: ["fill_username", "fill_password"]
    on_error: "fill_form_retry"  # 局部错误处理
  
  click_login:
    node_type: atom
    atom_name: click_element
    params:
      element: "login_button"
    on_error: "login_click_handler"  # 节点级错误处理
  
  # === 错误处理子图 ===
  error_handler:
    node_type: conditional
    condition: "error.type == 'timeout'"
    then_branch:
      - node_type: atom
        atom_name: log_event
        params:
          event_type: "timeout_error"
          data: "${error}"
      - node_type: atom
        atom_name: retry_execute
        params:
          max_retries: 3
          backoff: 1.0
    else_branch:
      - node_type: atom
        atom_name: escalate_to_human
        params:
          reason: "${error.message}"
  
  fill_form_retry:
    node_type: retry
    max_retries: 2
    on_exhausted: "fill_form_fallback"  # 重试耗尽后的处理
  
  fill_form_fallback:
    node_type: atom
    atom_name: log_event
    params:
      event_type: "form_fill_failed"
      data: "${error}"
```

**错误处理层级**：
1. **节点级**：单个原子的 `on_error`
2. **序列级**：序列中任意失败的 `on_error`
3. **图级**：整个执行图的 `on_error`

**错误处理策略**：
| 策略 | 描述 | YAML语法 |
|------|------|---------|
| retry | 重试N次 | `node_type: retry` |
| fallback | 执行备用路径 | `on_error: "fallback_node"` |
| skip | 跳过当前节点 | `on_error: {action: "skip"}` |
| abort | 终止执行 | `on_error: {action: "abort"}` |
| escalate | 升级处理（人工/AI） | `on_error: {action: "escalate"}` |

---

### 原子性能画像（DC2提议，DC3裁决通过）

```python
@dataclass
class AtomPerformanceProfile:
    """原子性能画像"""
    atom_name: str
    version: str
    
    # 延迟指标
    avg_execution_time: float  # 平均执行时间（ms）
    p50_execution_time: float  # P50延迟
    p95_execution_time: float  # P95延迟
    p99_execution_time: float  # P99延迟
    
    # 可靠性指标
    success_rate: float  # 成功率（0-1）
    failure_rate: float  # 失败率
    total_executions: int  # 总执行次数
    
    # 资源消耗
    avg_cpu_percent: float  # 平均CPU占用
    avg_memory_mb: float  # 平均内存占用
    requires_gpu: bool  # 是否需要GPU
    
    # 并发限制
    max_concurrent: int  # 最大并发数
    rate_limit: Optional[float]  # 频率限制（次/秒）
    
    # 元数据
    last_updated: datetime
    measurement_window: str  # 测量时间窗口（如"24h", "7d"）


class PerformanceProfiler:
    """性能分析器"""
    
    def __init__(self):
        self.profiles: Dict[str, AtomPerformanceProfile] = {}
        self._raw_metrics: List[ExecutionMetric] = []
    
    def record_execution(self, atom_name: str, result: AtomResult, 
                        resource_usage: ResourceUsage):
        """记录原子执行数据"""
        metric = ExecutionMetric(
            atom_name=atom_name,
            execution_time=result.execution_time,
            success=result.success,
            resource_usage=resource_usage,
            timestamp=datetime.now()
        )
        self._raw_metrics.append(metric)
    
    def update_profile(self, atom_name: str):
        """更新原子性能画像"""
        metrics = [m for m in self._raw_metrics if m.atom_name == atom_name]
        if not metrics:
            return
        
        # 计算统计指标
        times = [m.execution_time * 1000 for m in metrics]  # 转ms
        self.profiles[atom_name] = AtomPerformanceProfile(
            atom_name=atom_name,
            version="1.0.0",
            avg_execution_time=mean(times),
            p50_execution_time=percentile(times, 50),
            p95_execution_time=percentile(times, 95),
            p99_execution_time=percentile(times, 99),
            success_rate=sum(1 for m in metrics if m.success) / len(metrics),
            failure_rate=1 - success_rate,
            total_executions=len(metrics),
            # ... 其他指标
        )
    
    def get_optimal_path(self, intent: str) -> Optional[ExecutionGraph]:
        """根据性能画像选择最优执行路径"""
        # 检索所有匹配意图的执行图
        candidate_graphs = self.graph_store.find_by_intent(intent)
        
        # 计算每个图的预估总延迟和成功率
        scored_graphs = []
        for graph in candidate_graphs:
            total_latency = 0
            total_success_rate = 1.0
            for node in graph.nodes.values():
                profile = self.profiles.get(node.atom_name)
                if profile:
                    total_latency += profile.p95_execution_time
                    total_success_rate *= profile.success_rate
            
            scored_graphs.append({
                "graph": graph,
                "score": total_success_rate / max(total_latency, 1),  # 成功率/延迟
            })
        
        # 返回得分最高的图
        if scored_graphs:
            return max(scored_graphs, key=lambda x: x["score"])["graph"]
        return None
```

---

### 原子调试可视化工具（DC2提议，DC3裁决通过）

```python
@dataclass
class ExecutionTrace:
    """执行追踪数据"""
    graph_id: str
    trace_id: str
    start_time: datetime
    end_time: Optional[datetime]
    status: str  # running, success, failed, aborted
    node_traces: Dict[str, NodeTrace]  # 节点追踪数据
    error: Optional[str]


@dataclass
class NodeTrace:
    """节点执行追踪"""
    node_id: str
    atom_name: Optional[str]
    start_time: datetime
    end_time: Optional[datetime]
    status: str  # pending, running, success, failed, skipped
    input_params: Dict[str, Any]
    output: Optional[Any]
    error: Optional[str]
    duration_ms: Optional[float]
    children_traces: List['NodeTrace']


class ExecutionDebugger:
    """执行调试器"""
    
    def __init__(self, trace_store: TraceStore):
        self.trace_store = trace_store
    
    def get_trace(self, trace_id: str) -> Optional[ExecutionTrace]:
        """获取执行追踪"""
        return self.trace_store.get(trace_id)
    
    def visualize_trace(self, trace_id: str) -> str:
        """生成追踪可视化（Mermaid格式）"""
        trace = self.get_trace(trace_id)
        if not trace:
            return "Trace not found"
        
        mermaid = "graph TD\n"
        for node_id, node_trace in trace.node_traces.items():
            # 节点颜色根据状态
            color = {"success": "green", "failed": "red", 
                    "running": "blue", "skipped": "gray"}.get(node_trace.status, "white")
            
            label = f"{node_id}"
            if node_trace.atom_name:
                label += f"({node_trace.atom_name})"
            if node_trace.duration_ms:
                label += f" [{node_trace.duration_ms:.0f}ms]"
            
            mermaid += f"    {node_id}[{label}]:::{color}\n"
            
            # 连接子节点
            for child_trace in node_trace.children_traces:
                mermaid += f"    {node_id} --> {child_trace.node_id}\n"
        
        return mermaid
    
    def replay_from_node(self, trace_id: str, node_id: str) -> str:
        """从指定节点重新开始执行"""
        original_trace = self.get_trace(trace_id)
        if not original_trace:
            raise ValueError(f"Trace {trace_id} not found")
        
        # 提取从node_id开始的子图
        subgraph = self._extract_subgraph(original_trace, node_id)
        
        # 执行子图
        new_trace_id = f"replay_{trace_id}_{node_id}"
        self.execute_graph(subgraph, trace_id=new_trace_id)
        return new_trace_id
    
    def compare_traces(self, trace_id1: str, trace_id2: str) -> Dict[str, Any]:
        """比较两个执行追踪的差异"""
        trace1 = self.get_trace(trace_id1)
        trace2 = self.get_trace(trace_id2)
        
        return {
            "duration_diff": trace1.end_time - trace1.start_time - (trace2.end_time - trace2.start_time),
            "failed_nodes_1": [n for n, t in trace1.node_traces.items() if t.status == "failed"],
            "failed_nodes_2": [n for n, t in trace2.node_traces.items() if t.status == "failed"],
            "performance_diff": {
                node_id: {
                    "diff_ms": trace1.node_traces[node_id].duration_ms - trace2.node_traces[node_id].duration_ms
                }
                for node_id in set(trace1.node_traces) & set(trace2.node_traces)
            }
        }
```

---

## ⚠️ 第十五轮新增风险

| 风险ID | 描述 | 概率 | 影响 | 缓解措施 |
|--------|------|------|------|----------|
| R016 | 数据流变量引用语法过于复杂 | 中 | 中 | 提供默认行为（自动连接），显式引用为可选 |
| R017 | 错误处理子图嵌套过深导致栈溢出 | 低 | 高 | 限制错误处理嵌套层数（最多3层） |
| R018 | 性能画像数据膨胀导致存储压力 | 中 | 低 | 数据聚合+定期清理+采样存储 |
| R019 | MVP原子选择偏差导致核心功能不完整 | 中 | 高 | 每批次迁移后验证功能覆盖率 |

---

## 🔧 第十六轮补充（真实探讨收敛成果）

### 执行语义形式化定义（DC2提议，DC1补充，DC3裁决通过）

```
执行语义（Operational Semantics）：

【ATOM节点】
  ┌─────────────────────────────────────────────┐
  │ ATOM(a, params) → Result                    │
  │   if validate(params):                      │
  │     result = a.execute(params)              │
  │     if result.success:                      │
  │       return result                         │
  │     else if on_error exists:                │
  │       return execute(on_error)              │
  │     else:                                   │
  │       return Failure(result.error)          │
  │   else:                                     │
  │     return Failure("Invalid params")        │
  └─────────────────────────────────────────────┘

【SEQUENCE节点】
  ┌─────────────────────────────────────────────┐
  │ SEQUENCE([n1, n2, ...]) → Result            │
  │   for n in [n1, n2, ...]:                   │
  │     result = execute(n)                     │
  │     if result.failed:                       │
  │       if on_error exists:                   │
  │         err_result = execute(on_error)      │
  │         if err_result.aborted:              │
  │           return err_result                 │
  │         # else: continue                    │
  │       else:                                 │
  │         return result                       │
  │   return last_result                        │
  └─────────────────────────────────────────────┘

【PARALLEL节点】
  ┌─────────────────────────────────────────────┐
  │ PARALLEL([n1, n2, ...]) → Result            │
  │   results = concurrent_execute(...)         │
  │   if all(results.success):                  │
  │     return Success(merge(results))          │
  │   elif any(results.success):                │
  │     return PartialSuccess(results)          │
  │   else:                                     │
  │     if on_error exists:                     │
  │       return execute(on_error)              │
  │     else:                                   │
  │       return Failure(all_errors)            │
  └─────────────────────────────────────────────┘

【CONDITIONAL节点】
  ┌─────────────────────────────────────────────┐
  │ CONDITIONAL(cond, then, else)               │
  │   try:                                      │
  │     if evaluate(cond):                      │
  │       return execute(then)                  │
  │     else:                                   │
  │       return execute(else)                  │
  │   except EvaluationError:                   │
  │     if on_error exists:                     │
  │       return execute(on_error)              │
  │     else:                                   │
  │       return Failure("Cond error")          │
  └─────────────────────────────────────────────┘

【LOOP节点】
  ┌─────────────────────────────────────────────┐
  │ LOOP(body, cond, max_iter) → Result         │
  │   for i in range(max_iter):                 │
  │     if not evaluate(cond):                  │
  │       break                                 │
  │     result = execute(body)                  │
  │     if result.failed:                       │
  │       if on_error exists:                   │
  │         err = execute(on_error)             │
  │         if err.aborted:                     │
  │           return err                        │
  │       else:                                 │
  │         return result                       │
  │   return result                             │
  └─────────────────────────────────────────────┘

【RETRY节点】
  ┌─────────────────────────────────────────────┐
  │ RETRY(target, max_retries, backoff)         │
  │   for i in range(max_retries + 1):          │
  │     result = execute(target)                │
  │     if result.success:                      │
  │       return result                         │
  │     if i < max_retries:                     │
  │       sleep(backoff * (2 ** i))             │
  │   if on_exhausted exists:                   │
  │     return execute(on_exhausted)            │
  │   else:                                     │
  │     return result                           │
  └─────────────────────────────────────────────┘
```

---

### 价值主张量化（DC1提议，DC3裁决通过）

**原子化架构 vs 当前架构预期对比**（需实际验证）：

| 指标 | 当前架构 | 原子化架构（预期） | 提升幅度 | 验证方式 |
|------|---------|------------------|---------|---------|
| 新功能开发时间 | 2周 | 3天（组合原子） | 70%↓ | 对比实际开发任务 |
| Bug修复时间 | 1周 | 2天（定位到原子） | 60%↓ | 对比实际Bug修复 |
| 代码复用率 | 30% | 80%（原子复用） | 167%↑ | 代码分析工具 |
| 测试覆盖率 | 60% | 90%（原子级测试） | 50%↑ | 覆盖率报告 |
| 新人上手时间 | 2周 | 3天（理解原子库） | 75%↓ | 新人跟踪 |
| 架构变更影响范围 | 5+文件 | 1-2个原子 | 60%↓ | 变更分析 |

**注意**：以上数字为预期值，实际效果需在Phase 4迁移验证阶段测量。

---

### 架构回退决策树（DC2提议，DC1补充，DC3裁决通过）

**回退决策树**：

```
                        原子化架构可行吗？
                              │
                    ┌─────────┴─────────┐
                    │                   │
              Phase 1评估          Phase 3评估
              (第10周)             (第20周)
                    │                   │
              ┌─────┴─────┐       ┌─────┴─────┐
              │           │       │           │
           原子OK      原子失败   OK        失败
              │           │       │           │
          继续Phase 2  回退到   继续      架构级回退
                     维度化     Phase 4   到维度化
```

**架构级回退触发条件（满足任一即回退）**：

| 条件ID | 触发条件 | 评估时间点 | 评估方式 |
|--------|---------|-----------|---------|
| RC-001 | L0原子延迟>20ms且无法优化 | Phase 1完成后 | 性能基准测试 |
| RC-002 | 执行图引擎72h内崩溃>5次 | Phase 2完成后 | 稳定性测试 |
| RC-003 | 意图驱动首次准确率<40% | Phase 3完成后 | 意图解析测试 |
| RC-004 | 全功能回归<85% | Phase 4完成后 | 回归测试 |
| RC-005 | 团队连续4周无法完成原子化开发任务 | 全程 | 任务完成率统计 |

**回退操作清单**：
- [ ] 保留原子库作为工具函数库
- [ ] 废弃执行图引擎和意图驱动层
- [ ] 回退到维度化架构的事件通信模式
- [ ] 将原子包装为维度接口
- [ ] 记录回退原因，形成架构决策记录（ADR）
- [ ] 总结教训，更新架构演进文档

---

## 📌 DCALL探讨总结（第十二-十六轮真实探讨）

### 探讨轮次统计

| 轮次 | DC1攻击数 | DC2补充数 | DC3裁决数 | 文档更新 |
|------|----------|----------|----------|---------|
| 第十二轮 | 7 | 3 | 7 | v1.0→v1.1 |
| 第十三轮 | 5 | 2 | 7 | v1.1→v1.2 |
| 第十四轮 | 5 | 2 | 5 | v1.2→v1.3 |
| 第十五轮 | 3 | 2 | 5 | v1.3→v1.4 |
| 第十六轮 | 3 | 2 | 3 | v1.4→v1.5 |
| **合计** | **23** | **11** | **27** | **5次更新** |

### 核心架构演进路径

```
初始方案（第十一轮）
  ↓ 第十二轮：原子清单/接口安全/注册/测试/沙箱/知识库
  补充基础设施
  ↓ 第十三轮：L0-L4五层重构/组合子分离/版本管理/调试工具
  架构重构
  ↓ 第十四轮：MVP收敛到40个原子/执行图数据结构/类型检查器
  范围收敛
  ↓ 第十五轮：MVP选择依据/数据流变量引用/错误处理子图/性能画像/调试可视化
  细节完善
  ↓ 第十六轮：执行语义形式化/价值主张量化/架构回退决策树
  最终收敛
```

### 最终架构 v1.5 总结

```
PROME 原子化架构 v1.5
├── L0-L4五层原子（MVP 40个，最终140个）
├── 组合子（5个核心：sequence, parallel, conditional, loop, retry）
├── 执行引擎（调度/追踪/异常/图引擎）
│   └── 执行语义形式化定义（6种节点类型）
├── 意图驱动（模板解析+执行图生成+知识库+学习器）
├── 基础设施
│   ├── 原子注册表（搜索/发现）
│   ├── 测试框架（单元/集成/性能）
│   ├── 安全沙箱（审计/权限/频率限制）
│   ├── 版本管理（依赖锁定/兼容性检查）
│   ├── 调试工具（追踪/可视化/重放/对比）
│   ├── 类型检查器（编译时验证）
│   └── 性能画像（延迟/成功率/资源消耗）
├── 数据流机制（变量引用语法 ${node_id.output}）
├── 错误处理（节点级/序列级/图级 + 5种策略）
└── 总工期：24周（1人）/ 12周（2人）

回退保障：
├── 5个回退触发条件
├── 6步回退操作清单
└── 架构决策记录（ADR）
```

### 下一步建议

1. **立即执行**：Phase 0（原子定义 + MVP原子选择依据验证）
2. **同步进行**：技术债清理 + 文档索引导航
3. **持续跟进**：安全合规检查 + 配置管理评估
4. **定期评估**：每阶段完成后检查回退触发条件
