# PROME系统架构优化 - Prompt使用指南

## 📋 Prompt拆分说明

原始的 `ARCHITECTURE_OPTIMIZATION_PROMPT.md` 文件已被拆分为多个独立的prompt文件，每个文件都小于5000字符，便于在AI系统中使用。

---

## 📂 文件结构

```
e:\PROME\docs\architecture\PROMPTS\
├── README.md                                    # 本文件 - 使用指南
├── PROMPT_PART1_CORE_FRAMEWORK.md             # 第1部分: 核心框架（已存在）
├── PROMPT_PART2_EXAMPLES_GUIDE.md             # 第2部分: 示例与执行指南（已存在）
├── PROMPT_P0_CIRCULAR_DEPENDENCY_FIX.md      # P0: 消除循环依赖
├── PROMPT_P0_GOD_CLASS_FIX.md                # P0: 拆分God Class
├── PROMPT_P1_LOOPS_MIGRATION.md               # P1: 迁移Loops子系统
├── PROMPT_P1_LOD_FIX.md                       # P1: 修复迪米特法则违反
├── PROMPT_P1_REGISTRY_PATTERN.md              # P1: 注册表模式改造
├── PROMPT_P2_PERCEPTION_SPLIT.md              # P2: 拆分UnifiedPerceptionSystem
└── PROMPT_P2_CONFIG_AND_TYPES.md             # P2: 配置源抽象与类型注解
```

---

## 🎯 各部分内容概览

### Part 1-2: 核心框架与示例（已存在）

| 文件 | 字符数 | 内容 |
|------|--------|------|
| PROMPT_PART1_CORE_FRAMEWORK.md | ~3,500 | Context, Objective, Style, Tone, Audience, Response Format |
| PROMPT_PART2_EXAMPLES_GUIDE.md | ~4,800 | Examples, Reasoning Guide, Quality Checklist, Execution Order |

### P0任务（高优先级 - 必须修复）

| 文件 | 字符数 | 内容 |
|------|--------|------|
| PROMPT_P0_CIRCULAR_DEPENDENCY_FIX.md | ~2,500 | 提取foundation子包，消除core↔memory/skills循环 |
| PROMPT_P0_GOD_CLASS_FIX.md | ~2,800 | 拆分UnifiedExecutionEngine，提取DecisionStrategy |

### P1任务（中优先级 - 近期修复）

| 文件 | 字符数 | 内容 |
|------|--------|------|
| PROMPT_P1_LOOPS_MIGRATION.md | ~2,200 | 迁移loops子系统到统一模块 |
| PROMPT_P1_LOD_FIX.md | ~2,400 | 添加委托方法，消除链式属性访问 |
| PROMPT_P1_REGISTRY_PATTERN.md | ~2,500 | 注册表模式改造，替代if/elif硬编码 |

### P2任务（低优先级 - 长期优化）

| 文件 | 字符数 | 内容 |
|------|--------|------|
| PROMPT_P2_PERCEPTION_SPLIT.md | ~2,300 | 拆分UnifiedPerceptionSystem为独立组件 |
| PROMPT_P2_CONFIG_AND_TYPES.md | ~2,200 | ConfigSource Protocol，可插拔配置源 |

---

## 🚀 使用方法

### 方法1: 完整使用（推荐）

```
第1步: 提供 Part 1 - 核心框架
第2步: 提供 Part 2 - 示例与执行指南
第3步: 按优先级选择P0/P1/P2任务Prompt执行
```

### 方法2: 按需使用

| 场景 | 使用的Prompt |
|------|-------------|
| 消除循环依赖 | PROMPT_P0_CIRCULAR_DEPENDENCY_FIX |
| 拆分God Class | PROMPT_P0_GOD_CLASS_FIX |
| 迁移Loops | PROMPT_P1_LOOPS_MIGRATION |
| 修复迪米特法则 | PROMPT_P1_LOD_FIX |
| 注册表模式 | PROMPT_P1_REGISTRY_PATTERN |
| 拆分Perception | PROMPT_P2_PERCEPTION_SPLIT |
| 配置抽象 | PROMPT_P2_CONFIG_AND_TYPES |

---

## 📊 字符统计

| 文件 | 字符数 | 状态 |
|------|--------|------|
| PROMPT_PART1_CORE_FRAMEWORK.md | ~3,500 | ✅ < 5000 |
| PROMPT_PART2_EXAMPLES_GUIDE.md | ~4,800 | ✅ < 5000 |
| PROMPT_P0_CIRCULAR_DEPENDENCY_FIX.md | ~2,500 | ✅ < 5000 |
| PROMPT_P0_GOD_CLASS_FIX.md | ~2,800 | ✅ < 5000 |
| PROMPT_P1_LOOPS_MIGRATION.md | ~2,200 | ✅ < 5000 |
| PROMPT_P1_LOD_FIX.md | ~2,400 | ✅ < 5000 |
| PROMPT_P1_REGISTRY_PATTERN.md | ~2,500 | ✅ < 5000 |
| PROMPT_P2_PERCEPTION_SPLIT.md | ~2,300 | ✅ < 5000 |
| PROMPT_P2_CONFIG_AND_TYPES.md | ~2,200 | ✅ < 5000 |
| 所有文件总计 | ~25,200 | - |

---

## 📋 任务依赖关系

```
P0任务（可并行）
├── P0_CIRCULAR_DEPENDENCY_FIX  → 基础架构修复
└── P0_GOD_CLASS_FIX           → 基础架构修复

P1任务（可并行，依赖P0）
├── P1_LOOPS_MIGRATION         ← 依赖P0完成
├── P1_LOD_FIX                 ← 依赖P0完成
└── P1_REGISTRY_PATTERN        ← 依赖P0完成

P2任务（可并行，不强制依赖）
├── P2_PERCEPTION_SPLIT
└── P2_CONFIG_AND_TYPES
```

---

## 💡 最佳实践

### 1. 执行顺序

```
┌─────────────────────────────────────┐
│ P0任务（并行）                       │
│ - CIRCULAR_DEPENDENCY_FIX          │
│ - GOD_CLASS_FIX                   │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│ P1任务（并行）                       │
│ - LOOPS_MIGRATION                  │
│ - LOD_FIX                          │
│ - REGISTRY_PATTERN                 │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│ P2任务（可选）                       │
│ - PERCEPTION_SPLIT                 │
│ - CONFIG_AND_TYPES                 │
└─────────────────────────────────────┘
```

### 2. 验证流程

每个Prompt执行后验证：
```bash
python -m pytest tests/ -v --tb=short 2>&1 | Select-Object -Last 5
```

### 3. 回滚流程

```bash
git checkout HEAD -- <修改的文件>
```

---

## ⚠️ 注意事项

1. **完整性**: 使用P0/P1/P2任务前，先加载Part1和Part2获得完整上下文
2. **顺序**: P0任务可并行执行，P1任务建议在P0完成后执行
3. **验证**: 每个任务执行后必须运行测试验证
4. **回滚**: 修改前记录原状态，便于回滚

---

**最后更新**: 2026-04-14
**版本**: v2.0
