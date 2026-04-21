# PROME 文档迁移清单

**迁移日期**: 2026-04-10  
**迁移执行者**: 文档整合与优化专家  
**迁移目的**: 整理历史文档，优化项目文档结构

---

## 一、迁移概览

| 项目 | 数量 |
|------|------|
| 迁移文件总数 | 11 |
| 源目录 | PROME 根目录 |
| 目标目录 | docs/archive/ |

---

## 二、迁移文件详细清单

### 2.1 核心文档备份

| 序号 | 文件名称 | 原始路径 | 新路径 | 迁移原因 |
|------|----------|----------|--------|----------|
| 1 | README_OLD_BACKUP.md | e:\PROME\README_OLD_BACKUP.md | e:\PROME\docs\archive\README_OLD_BACKUP.md | 原始 README.md 备份文件，已被新版本替换 |

### 2.2 模块文档（已整合至 docs/modules/）

| 序号 | 文件名称 | 原始路径 | 新路径 | 替代文档 |
|------|----------|----------|--------|----------|
| 2 | INNER_LOOP_README.md | e:\PROME\INNER_LOOP_README.md | e:\PROME\docs\archive\INNER_LOOP_README.md | docs/modules/inner-loop.md |
| 3 | MIDDLE_LOOP_README.md | e:\PROME\MIDDLE_LOOP_README.md | e:\PROME\docs\archive\MIDDLE_LOOP_README.md | docs/modules/middle-loop.md |
| 4 | KNOWLEDGE_GRAPH_DOCUMENTATION.md | e:\PROME\KNOWLEDGE_GRAPH_DOCUMENTATION.md | e:\PROME\docs\archive\KNOWLEDGE_GRAPH_DOCUMENTATION.md | docs/modules/knowledge-graph.md |
| 5 | RL_MODULE_DOCUMENTATION.md | e:\PROME\RL_MODULE_DOCUMENTATION.md | e:\PROME\docs\archive\RL_MODULE_DOCUMENTATION.md | docs/modules/rl-module.md |

### 2.3 优化文档（已整合至 docs/optimization/）

| 序号 | 文件名称 | 原始路径 | 新路径 | 替代文档 |
|------|----------|----------|--------|----------|
| 6 | SYSTEM_OPTIMIZATION.md | e:\PROME\SYSTEM_OPTIMIZATION.md | e:\PROME\docs\archive\SYSTEM_OPTIMIZATION.md | docs/optimization/optimization-guide.md |
| 7 | PERFORMANCE_OPTIMIZATION_REPORT.md | e:\PROME\PERFORMANCE_OPTIMIZATION_REPORT.md | e:\PROME\docs\archive\PERFORMANCE_OPTIMIZATION_REPORT.md | docs/optimization/performance-report.md |
| 8 | OPTIMIZATION_CATALOG.md | e:\PROME\OPTIMIZATION_CATALOG.md | e:\PROME\docs\archive\OPTIMIZATION_CATALOG.md | docs/optimization/optimization-catalog.md |

### 2.4 系统文档（已整合至 docs/architecture/）

| 序号 | 文件名称 | 原始路径 | 新路径 | 替代文档 |
|------|----------|----------|--------|----------|
| 9 | SYSTEM_ARCHITECTURE_ASSESSMENT.md | e:\PROME\SYSTEM_ARCHITECTURE_ASSESSMENT.md | e:\PROME\docs\archive\SYSTEM_ARCHITECTURE_ASSESSMENT.md | docs/architecture/overview.md |

### 2.5 实验报告（已整合至 docs/experiments/）

| 序号 | 文件名称 | 原始路径 | 新路径 | 替代文档 |
|------|----------|----------|--------|----------|
| 10 | RL_EXPERIMENT_REPORT.md | e:\PROME\RL_EXPERIMENT_REPORT.md | e:\PROME\docs\archive\RL_EXPERIMENT_REPORT.md | docs/experiments/rl-experiments.md |

### 2.6 用户指南（已整合至 docs/guides/）

| 序号 | 文件名称 | 原始路径 | 新路径 | 替代文档 |
|------|----------|----------|--------|----------|
| 11 | PROME_OPERATION_MANUAL.md | e:\PROME\PROME_OPERATION_MANUAL.md | e:\PROME\docs\archive\PROME_OPERATION_MANUAL.md | docs/guides/operation-manual.md |

---

## 三、新文档结构

迁移后的文档结构如下：

```
e:\PROME\
├── README.md                          # 项目主 README（新版）
├── CHANGELOG.md                       # 版本变更日志
├── CONTRIBUTING.md                    # 贡献指南
├── docs-migration-report.md           # 文档迁移报告
├── document-migration-checklist.md    # 本清单文件
└── docs/
    ├── archive/                       # 历史文档归档目录
    │   ├── README_OLD_BACKUP.md
    │   ├── INNER_LOOP_README.md
    │   ├── MIDDLE_LOOP_README.md
    │   ├── KNOWLEDGE_GRAPH_DOCUMENTATION.md
    │   ├── RL_MODULE_DOCUMENTATION.md
    │   ├── RL_EXPERIMENT_REPORT.md
    │   ├── SYSTEM_OPTIMIZATION.md
    │   ├── PERFORMANCE_OPTIMIZATION_REPORT.md
    │   ├── OPTIMIZATION_CATALOG.md
    │   ├── SYSTEM_ARCHITECTURE_ASSESSMENT.md
    │   └── PROME_OPERATION_MANUAL.md
    ├── architecture/                  # 架构文档
    │   ├── overview.md
    │   └── three-loop-system.md
    ├── modules/                       # 模块技术文档
    │   ├── inner-loop.md
    │   ├── middle-loop.md
    │   ├── outer-loop.md
    │   ├── memory-system.md
    │   ├── skill-library.md
    │   ├── sandbox.md
    │   ├── rl-module.md
    │   └── knowledge-graph.md
    ├── guides/                        # 用户指南
    │   ├── installation.md
    │   ├── configuration.md
    │   ├── operation-manual.md
    │   └── troubleshooting.md
    ├── optimization/                  # 优化文档
    │   ├── performance-report.md
    │   ├── optimization-guide.md
    │   └── optimization-catalog.md
    ├── development/                   # 开发文档
    │   ├── api-reference.md
    │   ├── extension-guide.md
    │   └── testing-guide.md
    └── experiments/                   # 实验报告
        └── rl-experiments.md
```

---

## 四、链接修复记录

在文档迁移过程中，发现并修复了以下链接问题：

| 文件 | 原链接 | 修复后链接 | 问题说明 |
|------|--------|------------|----------|
| docs/guides/troubleshooting.md | ../../README_NEW.md | ../../README.md | 引用了已不存在的 README_NEW.md |
| docs/guides/installation.md | ../../README_NEW.md | ../../README.md | 引用了已不存在的 README_NEW.md |

---

## 五、待处理事项

### 5.1 缺失文件

无

### 5.2 外部链接验证

| URL | 状态 | 说明 |
|-----|------|------|
| https://keepachangelog.com/en/1.0.0/ | 有效 | CHANGELOG 格式参考 |
| https://semver.org/spec/v2.0.0.html | 未验证 | 网络原因无法访问 |
| https://www.python.org/downloads/ | 有效 | Python 官网 |
| https://www.python.org/dev/peps/pep-0008/ | 有效 | PEP8 规范 |

---

## 六、迁移确认

- [x] 所有历史文档已移动至 docs/archive/ 目录
- [x] 文档链接已修复
- [x] 新文档结构已建立
- [x] 迁移清单已生成

---

**备注**: 归档文件夹中的历史文档仅作参考保留，不建议在日常开发中引用。如需查阅历史版本内容，请访问 docs/archive/ 目录。
