# PROME 文档迁移清单

**版本**: v1.0  
**日期**: 2026-04-13  
**状态**: 待执行

---

## 📋 迁移说明

本文档列出了需要从当前位置移动到新分类目录的文档清单。执行迁移前请：

1. **备份项目**: 确保有完整的代码备份
2. **关闭IDE**: 避免文件锁定问题
3. **检查引用**: 迁移后需要更新所有文档内部引用

---

## 📚 迁移清单

### 阶段一：Tutorial（教程）迁移

| 当前位置 | 目标位置 | 状态 | 备注 |
|----------|----------|------|------|
| `docs/guides/installation.md` | `docs/tutorials/installation.md` | ⏳ 待迁移 | 安装教程 |
| `prome-claw/QUICK_START.md` | `docs/tutorials/quick-start-claw.md` | ⏳ 待迁移 | Claw快速开始 |

**迁移命令**:
```powershell
Move-Item -Path "docs\guides\installation.md" -Destination "docs\tutorials\installation.md"
Move-Item -Path "prome-claw\QUICK_START.md" -Destination "docs\tutorials\quick-start-claw.md"
```

---

### 阶段二：How-to Guide（操作指南）迁移

| 当前位置 | 目标位置 | 状态 | 备注 |
|----------|----------|------|------|
| `docs/guides/configuration.md` | `docs/how-to/guides/configuration.md` | ⏳ 待迁移 | 配置指南 |
| `docs/guides/operation-manual.md` | `docs/how-to/guides/operation-manual.md` | ⏳ 待迁移 | 操作手册 |
| `docs/guides/troubleshooting.md` | `docs/how-to/guides/troubleshooting.md` | ⏳ 待迁移 | 故障排除 |
| `docs/development/extension-guide.md` | `docs/how-to/development/extension-guide.md` | ⏳ 待迁移 | 扩展指南 |
| `docs/development/testing-guide.md` | `docs/how-to/development/testing-guide.md` | ⏳ 待迁移 | 测试指南 |
| `docs/optimization/optimization-guide.md` | `docs/how-to/optimization/optimization-guide.md` | ⏳ 待迁移 | 优化指南 |
| `docs/OPERATIONS.md` | `docs/how-to/guides/operations.md` | ⏳ 待迁移 | 运维手册 |

**迁移命令**:
```powershell
# 创建目标目录
New-Item -ItemType Directory -Force -Path "docs\how-to\guides", "docs\how-to\development", "docs\how-to\optimization"

# 移动文件
Move-Item -Path "docs\guides\configuration.md" -Destination "docs\how-to\guides\configuration.md"
Move-Item -Path "docs\guides\operation-manual.md" -Destination "docs\how-to\guides\operation-manual.md"
Move-Item -Path "docs\guides\troubleshooting.md" -Destination "docs\how-to\guides\troubleshooting.md"
Move-Item -Path "docs\development\extension-guide.md" -Destination "docs\how-to\development\extension-guide.md"
Move-Item -Path "docs\development\testing-guide.md" -Destination "docs\how-to\development\testing-guide.md"
Move-Item -Path "docs\optimization\optimization-guide.md" -Destination "docs\how-to\optimization\optimization-guide.md"
Move-Item -Path "docs\OPERATIONS.md" -Destination "docs\how-to\guides\operations.md"
```

---

### 阶段三：Reference（参考文档）迁移

| 当前位置 | 目标位置 | 状态 | 备注 |
|----------|----------|------|------|
| `docs/API_REFERENCE.md` | `docs/reference/api/api-reference.md` | ⏳ 待迁移 | API参考 |
| `docs/MODEL_CONFIGURATION.md` | `docs/reference/api/model-configuration.md` | ⏳ 待迁移 | 模型配置 |
| `docs/modules/inner-loop.md` | `docs/reference/modules/inner-loop.md` | ⏳ 待迁移 | Inner Loop模块 |
| `docs/modules/middle-loop.md` | `docs/reference/modules/middle-loop.md` | ⏳ 待迁移 | Middle Loop模块 |
| `docs/modules/outer-loop.md` | `docs/reference/modules/outer-loop.md` | ⏳ 待迁移 | Outer Loop模块 |
| `docs/modules/memory-system.md` | `docs/reference/modules/memory-system.md` | ⏳ 待迁移 | 记忆系统 |
| `docs/modules/skill-library.md` | `docs/reference/modules/skill-library.md` | ⏳ 待迁移 | 技能库 |
| `docs/modules/sandbox.md` | `docs/reference/modules/sandbox.md` | ⏳ 待迁移 | 沙盒环境 |
| `docs/modules/rl-module.md` | `docs/reference/modules/rl-module.md` | ⏳ 待迁移 | 强化学习模块 |
| `docs/modules/knowledge-graph.md` | `docs/reference/modules/knowledge-graph.md` | ⏳ 待迁移 | 知识图谱 |
| `docs/optimization/optimization-catalog.md` | `docs/reference/optimization/optimization-catalog.md` | ⏳ 待迁移 | 优化目录 |
| `docs/optimization/performance-report.md` | `docs/reference/optimization/performance-report.md` | ⏳ 待迁移 | 性能报告 |

**迁移命令**:
```powershell
# 创建目标目录
New-Item -ItemType Directory -Force -Path "docs\reference\api", "docs\reference\modules", "docs\reference\optimization"

# 移动文件
Move-Item -Path "docs\API_REFERENCE.md" -Destination "docs\reference\api\api-reference.md"
Move-Item -Path "docs\MODEL_CONFIGURATION.md" -Destination "docs\reference\api\model-configuration.md"
Move-Item -Path "docs\modules\inner-loop.md" -Destination "docs\reference\modules\inner-loop.md"
Move-Item -Path "docs\modules\middle-loop.md" -Destination "docs\reference\modules\middle-loop.md"
Move-Item -Path "docs\modules\outer-loop.md" -Destination "docs\reference\modules\outer-loop.md"
Move-Item -Path "docs\modules\memory-system.md" -Destination "docs\reference\modules\memory-system.md"
Move-Item -Path "docs\modules\skill-library.md" -Destination "docs\reference\modules\skill-library.md"
Move-Item -Path "docs\modules\sandbox.md" -Destination "docs\reference\modules\sandbox.md"
Move-Item -Path "docs\modules\rl-module.md" -Destination "docs\reference\modules\rl-module.md"
Move-Item -Path "docs\modules\knowledge-graph.md" -Destination "docs\reference\modules\knowledge-graph.md"
Move-Item -Path "docs\optimization\optimization-catalog.md" -Destination "docs\reference\optimization\optimization-catalog.md"
Move-Item -Path "docs\optimization\performance-report.md" -Destination "docs\reference\optimization\performance-report.md"
```

---

### 阶段四：Explanation（解释说明）迁移

| 当前位置 | 目标位置 | 状态 | 备注 |
|----------|----------|------|------|
| `docs/ARCHITECTURE.md` | `docs/explanation/architecture/architecture-detail.md` | ⏳ 待迁移 | 架构详解 |
| `docs/architecture/overview.md` | `docs/explanation/architecture/overview.md` | ⏳ 待迁移 | 架构概述 |
| `docs/architecture/three-loop-system.md` | `docs/explanation/architecture/three-loop-system.md` | ⏳ 待迁移 | 三环系统 |
| `docs/NATIVE_WEB_LEARNING_DESIGN.md` | `docs/explanation/design/native-web-learning-design.md` | ⏳ 待迁移 | 原生网页学习设计 |
| `docs/WEB_LEARNING_IMPLEMENTATION.md` | `docs/explanation/design/web-learning-implementation.md` | ⏳ 待迁移 | 网页学习实现 |
| `docs/WEB_LEARNING_FEASIBILITY.md` | `docs/explanation/design/web-learning-feasibility.md` | ⏳ 待迁移 | 网页学习可行性 |
| `docs/WEB_LEARNING_EXISTING_CAPABILITIES.md` | `docs/explanation/design/web-learning-capabilities.md` | ⏳ 待迁移 | 现有学习能力 |
| `docs/DISTILLATION_INTEGRATION_PLAN.md` | `docs/explanation/design/distillation-integration-plan.md` | ⏳ 待迁移 | 蒸馏集成计划 |
| `docs/MODULE_COLLABORATION_ANALYSIS.md` | `docs/explanation/design/module-collaboration-analysis.md` | ⏳ 待迁移 | 模块协作分析 |
| `docs/experiments/rl-experiments.md` | `docs/explanation/experiments/rl-experiments.md` | ⏳ 待迁移 | 强化学习实验 |

**迁移命令**:
```powershell
# 创建目标目录
New-Item -ItemType Directory -Force -Path "docs\explanation\architecture", "docs\explanation\design", "docs\explanation\experiments"

# 移动文件
Move-Item -Path "docs\ARCHITECTURE.md" -Destination "docs\explanation\architecture\architecture-detail.md"
Move-Item -Path "docs\architecture\overview.md" -Destination "docs\explanation\architecture\overview.md"
Move-Item -Path "docs\architecture\three-loop-system.md" -Destination "docs\explanation\architecture\three-loop-system.md"
Move-Item -Path "docs\NATIVE_WEB_LEARNING_DESIGN.md" -Destination "docs\explanation\design\native-web-learning-design.md"
Move-Item -Path "docs\WEB_LEARNING_IMPLEMENTATION.md" -Destination "docs\explanation\design\web-learning-implementation.md"
Move-Item -Path "docs\WEB_LEARNING_FEASIBILITY.md" -Destination "docs\explanation\design\web-learning-feasibility.md"
Move-Item -Path "docs\WEB_LEARNING_EXISTING_CAPABILITIES.md" -Destination "docs\explanation\design\web-learning-capabilities.md"
Move-Item -Path "docs\DISTILLATION_INTEGRATION_PLAN.md" -Destination "docs\explanation\design\distillation-integration-plan.md"
Move-Item -Path "docs\MODULE_COLLABORATION_ANALYSIS.md" -Destination "docs\explanation\design\module-collaboration-analysis.md"
Move-Item -Path "docs\experiments\rl-experiments.md" -Destination "docs\explanation\experiments\rl-experiments.md"
```

---

## ⚠️ 迁移后需要更新的内容

### 1. 文档内部引用

迁移后需要更新所有文档中的相对路径引用：

**示例**:
```markdown
# 迁移前
- [架构概述](architecture/overview.md)

# 迁移后
- [架构概述](../explanation/architecture/overview.md)
```

### 2. README.md 主文档

更新主README.md中的文档链接：

**需要更新的部分**:
- 文档导航章节
- 快速开始章节
- 相关资源章节

### 3. 代码中的文档引用

检查代码注释中是否有文档路径引用，如有需要同步更新。

---

## 📊 迁移统计

| 分类 | 待迁移文档数 | 已迁移 | 待处理 |
|------|--------------|--------|--------|
| Tutorial | 2 | 0 | 2 |
| How-to Guide | 7 | 0 | 7 |
| Reference | 12 | 0 | 12 |
| Explanation | 10 | 0 | 10 |
| **总计** | **31** | **0** | **31** |

---

## 📝 迁移执行建议

### 建议1: 分批执行

不要一次性迁移所有文档，建议按阶段执行：
1. 先迁移Tutorial和How-to（用户最常用）
2. 再迁移Reference（开发者常用）
3. 最后迁移Explanation（高级用户使用）

### 建议2: 保留原位置

迁移后在原位置保留一个重定向文件：

```markdown
# 文档已迁移

本文档已迁移至新位置：[新文档路径](新路径)

请更新您的书签和引用。
```

### 建议3: 使用Git管理

迁移前创建专门的分支：
```bash
git checkout -b docs-reorganization
# 执行迁移
git add .
git commit -m "docs: reorganize documentation structure"
```

---

## ✅ 迁移完成检查清单

- [ ] 所有文档已移动到正确位置
- [ ] 文档内部引用已更新
- [ ] README.md主文档已更新
- [ ] 代码中的文档引用已更新
- [ ] 原位置重定向文件已创建
- [ ] 所有链接已验证有效
- [ ] Git提交已完成

---

**文档结束**

*本迁移清单由AI文档管理助手生成，执行前请仔细检查并备份项目。*
