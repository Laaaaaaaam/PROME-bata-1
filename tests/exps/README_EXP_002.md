# EXP-002_PROME 真实任务执行验证实验

> **实验编号**: EXP-002
> **实验目的**: 在真实环境下执行实际任务，暴露系统级协作隐患
> **核心原则**: 全量状态采集，宁多勿缺，完全依赖三脑架构自主决策执行

---

## 一、快速开始

### 1.1 运行实验

```bash
cd e:\PROME
python tests/exps/exp_002_real_tasks.py
```

### 1.2 更换任务

1. 打开 `tests/exps/exp_002_real_tasks.py`
2. 找到第 17-21 行的任务配置：
   ```python
   TASK_DESCRIPTION = "打开记事本，输入一段文字，保存到桌面"
   ```
3. 替换为新的任务提示词（参考 [TASK_DESCRIPTIONS.md](TASK_DESCRIPTIONS.md)）
4. 保存并重新运行

---

## 二、实验特性

### 2.1 全量状态采集

实验会自动采集以下数据：

| 数据类型 | 采集内容 | 存储位置 |
|---------|---------|---------|
| **ExecutionLog** | 每步执行日志 | `execution_system/execution_logs/` |
| **截图** | 每步执行前后截图 | `execution_system/screenshots/` |
| **协作日志** | 三脑协作日志 | `execution_system/collaboration_logs/` |
| **系统快照** | 执行前后系统状态 | `system_snapshots/` |
| **事件历史** | EventBus 事件 | `support_system/unified/events.json` |
| **能力评估** | CapabilityAssessor 评估 | `execution_system/capability_assessments/` |
| **失败记录** | 失败追踪日志 | `execution_system/failure_tracking/` |

### 2.2 自动截图

- ✅ 任务开始前截图（桌面状态）
- ✅ 每步执行后截图（动作效果）
- ✅ 状态变化时截图（事件触发）
- ✅ 任务完成后截图（最终状态）

### 2.3 详细日志

- ✅ 每步 ExecutionLog（包含决策链、执行链、验证链）
- ✅ 三脑协作日志（InnerLoop/MiddleLoop/OuterLoop 交互）
- ✅ 外部系统交互（EventBus/Memory/LLM）

---

## 三、任务提示词库

参考 [TASK_DESCRIPTIONS.md](TASK_DESCRIPTIONS.md) 获取完整任务列表。

### 推荐任务

| 任务编号 | 任务提示词 | 验证重点 | 预计耗时 |
|---------|-----------|---------|---------|
| **T01** | `"打开浏览器，搜索 Python 教程，学习装饰器的基本用法"` | 浏览器自动化 + 知识提取 | 5-10 分钟 |
| **T02** | `"打开记事本，输入一段文字，保存到桌面"` | 键鼠模拟 + 文件操作 | 3-5 分钟 |
| **T03** | `"搜索'杀戮尖塔 2 攻略'，学习卡牌选择策略"` | WebLearningTask 完整流程 | 10-20 分钟 |
| **T04** | `"打开浏览器，访问 2048 网页游戏，尝试玩几步"` | 实时感知 + 动态决策 | 5-10 分钟 |
| **T05** | `"尝试完成一个超出当前能力的复杂任务，观察系统如何处理失败"` | 失败恢复 + 学习能力 | 10-15 分钟 |

---

## 四、实验输出

### 4.1 输出目录结构

```
docs/exps/EXP_002_PROME 真实任务执行验证/task_YYYYMMDD_HHMMSS/
├── execution_system/
│   ├── execution_logs/       # 执行日志
│   ├── screenshots/          # 截图 + 元数据
│   ├── collaboration_logs/   # 三脑协作日志
│   ├── capability_assessments/  # 能力评估
│   └── failure_tracking/     # 失败记录
├── learning_system/
│   ├── loops/               # 三层循环日志
│   ├── distillation/        # 蒸馏日志
│   ├── memory/              # 记忆系统日志
│   └── ...
├── support_system/
│   ├── unified/             # 统一架构日志
│   ├── llm/                 # LLM 日志
│   └── core/                # 核心基础设施日志
├── cross_system_collaboration/  # 跨系统协作
├── system_snapshots/        # 系统快照
└── summary_report.json      # 汇总报告
```

### 4.2 汇总报告

实验完成后生成 `summary_report.json`，包含：

```json
{
  "task_id": "xxx",
  "task_description": "打开记事本，输入一段文字，保存到桌面",
  "experiment_time": "2026-04-16T12:34:56",
  "summary": {
    "total_execution_logs": 50,
    "total_screenshots": 100,
    "total_collaboration_logs": 50,
    "total_system_snapshots": 10,
    "total_events": 200,
    "total_capability_assessments": 30,
    "total_failures": 5
  },
  "by_system": {
    "execution_system": {...},
    "learning_system": {...},
    "support_system": {...}
  }
}
```

---

## 五、实验成功标准

### 5.1 任务完美执行标准

任务被认为"完美执行"需满足：

1. ✅ **三脑架构自主决策**：无硬编码步骤，Planner 自主选择动作
2. ✅ **Actor 正确执行**：pyautogui 操作成功，无坐标偏移
3. ✅ **Archivist 完整记录**：ExecutionLog 字段完整
4. ✅ **MemorySystem 正确存储**：日志存储到记忆系统
5. ✅ **EventBus 事件发布**：相关事件正确发布
6. ✅ **无系统崩溃**：无异常退出或无限循环
7. ✅ **全量状态采集**：截图、日志、快照完整

### 5.2 更换任务的时机

当任务达到"完美执行"标准后：
1. 记录实验结果到 [TASK_DESCRIPTIONS.md](TASK_DESCRIPTIONS.md) 的 4.1 表格
2. 备份实验报告
3. 修改 `TASK_DESCRIPTION` 为下一个任务
4. 开始下一次实验

---

## 六、常见问题

### Q1: 实验超时怎么办？

**A**: 实验默认超时时间为 300 秒（5 分钟）。如果任务复杂，可以修改 `exp_002_real_tasks.py` 中的 `max_wait_time` 变量。

### Q2: 截图太多占用空间怎么办？

**A**: 实验数据量预期为 1-5 GB/任务。建议：
- 使用外部存储
- 定期清理旧实验数据
- 仅保留关键步骤截图（需修改采集器）

### Q3: 实验失败如何调试？

**A**: 
1. 查看 `summary_report.json` 了解整体情况
2. 查看 `execution_system/execution_logs/` 了解每步执行
3. 查看 `execution_system/screenshots/` 了解执行过程
4. 查看 `execution_system/failure_tracking/` 了解失败原因

### Q4: 如何添加自定义采集？

**A**: 修改 `FullStateCollector` 类，添加新的采集方法。参考现有的 `capture_execution_log`、`capture_screenshot` 等方法。

---

## 七、实验记录

### 实验执行记录表

| 实验日期 | 任务编号 | 任务提示词 | 执行结果 | 发现问题 | 实验日志 |
|---------|---------|-----------|---------|---------|---------|
| 2026-04-17 | T02 | `"打开记事本，输入一段文字..."` | 📋 待执行 | - | - |
| 2026-04-17 | T01 | `"打开浏览器，搜索 Python 教程..."` | 📋 待执行 | - | - |
| 2026-04-17 | T03 | `"搜索'杀戮尖塔 2 攻略'..."` | 📋 待执行 | - | - |
| 2026-04-17 | T04 | `"打开浏览器，访问 2048 网页游戏..."` | 📋 待执行 | - | - |
| 2026-04-17 | T05 | `"尝试完成一个超出当前能力的复杂任务..."` | 📋 待执行 | - | - |

---

## 八、相关文档

- [TASK_DESCRIPTIONS.md](TASK_DESCRIPTIONS.md) - 任务提示词配置
- [EXP_002_PROME 真实任务执行验证实验规范.md](../../EXP_002_PROME 真实任务执行验证实验规范.md) - 实验规范
- [IMPLEMENTED_FEATURES.md](../../IMPLEMENTED_FEATURES.md) - 已实现功能清单

---

**实验脚本创建完成，等待执行指令。**

> **创建者**: 架构团队
> **创建时间**: 2026-04-16
> **最后更新**: 2026-04-16
