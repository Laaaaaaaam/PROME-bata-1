# EXP_003 Phase 0 问题与限制

> 实验日期: 2026-04-18
> 实验范围: Context RAM, Vector DB, Graph DB, Skill Evaluator, Skill Self-Writer

---

## 1. 实验设计发现的问题

### 1.1 技能函数签名规范缺失
- **严重程度**: 中
- **影响模块**: Skill Evaluator, Skill Self-Writer
- **问题描述**: 
  - Skill Evaluator的`_run_trial`方法将场景参数通过`**kwargs`传递给技能函数
  - Skill Self-Writer的`register_skill`内部调用`skill_func(_test=True)`测试技能
  - 两处都要求技能函数使用`def skill_func(**kwargs)`签名
  - 但架构文档和代码注释中未明确说明此规范
- **复现步骤**: 
  1. 定义技能函数`def skill_func(state): return {"success": True}`
  2. 使用Evaluator评估或Self-Writer注册
  3. 抛出TypeError: unexpected keyword argument
- **建议修复**:
  1. 在`foundation/schemas.py`或文档中定义技能函数标准签名
  2. 添加类型注解或装饰器验证
  3. 更新Evaluator和Self-Writer的错误提示信息

### 1.2 外部Registry接口类型约束
- **严重程度**: 低
- **影响模块**: Skill Self-Writer
- **问题描述**:
  - `register_skill`方法的`skill_registry_target`参数期望具有`register_new_skill(name, code, schema_doc)`方法
  - 传入普通dict会触发AttributeError
  - 代码中无类型提示或接口定义
- **复现步骤**:
  1. 调用`self_writer.register_skill(..., skill_registry_target={})`
  2. 抛出AttributeError: 'dict' object has no attribute 'register_new_skill'
- **建议修复**:
  1. 定义`SkillRegistryProtocol`接口
  2. 添加类型提示`skill_registry_target: Optional[SkillRegistryProtocol]`
  3. 在调用前检查`hasattr(skill_registry_target, 'register_new_skill')`

---

## 2. 实验限制

### 2.1 Vector DB 仅验证降级路径
- **限制描述**: 由于缺少Pinecone API Key，仅验证了未启用状态下的降级行为
- **影响**: 未验证实际的向量存储和检索功能
- **解决条件**: 配置有效的PINECONE_API_KEY和PINECONE环境变量

### 2.2 Graph DB 仅验证降级路径
- **限制描述**: 由于缺少Neo4j连接，仅验证了未启用状态下的降级行为
- **影响**: 未验证实际的图数据库存储、检索和关系操作功能
- **解决条件**: 部署Neo4j实例并配置NEO4J_URI/USERNAME/PASSWORD

### 2.3 Skill Self-Writer 使用Mock LLM
- **限制描述**: 使用硬编码的Mock LLM Provider，返回固定代码
- **影响**: 未验证真实LLM生成技能的场景
- **解决条件**: 配置有效的LLM Provider（OpenAI/智谱AI/Ollama）

### 2.4 未验证并发场景
- **限制描述**: 实验均为单线程执行，未测试并发读写
- **影响**: Context RAM的线程安全机制（threading.Lock）未在高并发下验证
- **解决条件**: 在Phase 4边界条件实验中添加并发测试

---

## 3. 已实现但本次实验未覆盖的功能

### 3.1 Context RAM
- ✅ `get_execution_log_by_id` - 按ID获取日志
- ✅ `get_hypothesis_by_id` - 按ID获取假设
- ✅ `get_hypotheses_by_status` - 按状态筛选假设

### 3.2 Skill Evaluator
- ✅ `evaluate_in_simulator` - 模拟器环境评估
- ✅ `get_evaluation_history` - 获取评估历史
- ✅ `get_best_skill` - 获取最佳技能

### 3.3 Skill Self-Writer
- ✅ `_generate_with_template` - 模板生成模式
- ✅ `get_generation_history` - 获取生成历史
- ✅ `get_registered_skills` - 获取已注册技能列表

---

## 4. Phase 1 实验发现的问题

### 4.1 retrieve_execution_logs 需要query参数
- **发现位置**: EXP_003_006 步骤3
- **严重程度**: 低
- **影响模块**: UnifiedMemorySystem
- **问题描述**: 
  - `UnifiedMemorySystem.retrieve_execution_logs(query, limit)`需要query参数
  - 实验脚本未传入query导致TypeError
  - 接口设计不够灵活，不支持"获取所有日志"的场景
- **建议修复**:
  1. 使query参数可选，默认值=""
  2. 或添加`get_all_execution_logs(limit)`方法
- **验证状态**: ✅ 已修复（传入查询字符串"test"）

### 4.2 LLM调用延迟较高
- **发现位置**: EXP_003_006, EXP_003_007
- **严重程度**: 中
- **影响模块**: LLMProvider, Inner Loop, Middle Loop
- **问题描述**: 
  - Inner Loop单次LLM调用约5.7秒（网络延迟+模型推理）
  - Middle Loop单次LLM调用约19.9秒（分析任务更复杂）
  - 对于实时性要求高的场景可能不够
- **影响分析**:
  - Inner Loop 4次调用约22.7秒，可接受
  - Middle Loop单次约20秒，分钟级反思场景可接受
  - 如果需要秒级响应，需考虑本地部署轻量模型
- **建议方案**:
  1. Inner Loop: 考虑本地部署qwen-7b或llama-8b模型
  2. Middle Loop: 当前延迟可接受，无需优化
  3. 添加LLM响应缓存机制

### 4.3 Middle Loop JSON解析容错
- **发现位置**: EXP_003_007 步骤2
- **严重程度**: 低
- **影响模块**: Middle Loop
- **问题描述**: 
  - LLM返回格式不符合预期JSON时，json.loads抛出异常
  - Middle Loop降级使用3个默认假设
  - 容错设计合理，但prompt可能需要优化
- **当前行为**: 降级使用默认假设，系统继续运行
- **建议改进**:
  1. 在prompt中强化JSON格式要求
  2. 添加重试机制（最多2次）
  3. 使用更鲁棒的JSON解析（尝试提取代码块中的JSON）
- **验证状态**: ✅ 降级机制有效

### 4.4 Outer Loop模板生成代码质量
- **发现位置**: EXP_003_008 步骤3/4
- **严重程度**: 中
- **影响模块**: Skill Self-Writer
- **问题描述**: 
  - 无LLM时Self-Writer使用模板生成代码
  - 模板代码缺少skill_func定义，导致评估分数低(0.30)
  - 技能被正确拒绝注册（分数<0.7阈值）
- **影响**: 无LLM环境下无法生成有效技能
- **建议修复**:
  1. 优化SkillTemplate，确保包含正确的skill_func定义
  2. 添加模板代码的预验证步骤
- **验证状态**: ✅ 拒绝机制正常工作

---

## 5. 后续实验建议

1. **Phase 2**: 验证单环闭环（完整Inner/Middle/Outer Loop流程）
2. **Phase 3**: 全系统集成实验（三环协同）
3. **Phase 4**: 性能基准和边界条件（并发、容量、超时）
4. **优化建议**: 考虑使用本地部署的轻量级LLM降低延迟

---

*ISSUES.md 更新时间: 2026-04-18 21:30*
