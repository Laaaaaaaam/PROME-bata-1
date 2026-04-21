# Reference（参考文档）

**适合人群**: 所有用户、开发者、集成人员

**目的**: 提供准确、完整的技术信息，供查阅使用

---

## 📚 参考文档分类

### API参考

系统对外接口规范

| 文档 | 描述 | 更新频率 |
|------|------|----------|
| [API参考](api/api-reference.md) | 完整的API接口文档 | 高（周度） |
| [模型配置](api/model-configuration.md) | LLM模型配置参数 | 中（月度） |

### 模块参考

各功能模块的技术文档

| 模块 | 描述 | 核心功能 |
|------|------|----------|
| [Inner Loop](modules/inner-loop.md) | 内循环模块 | 感知与执行循环 |
| [Middle Loop](modules/middle-loop.md) | 中循环模块 | 反思与学习循环 |
| [Outer Loop](modules/outer-loop.md) | 外循环模块 | 进化与优化循环 |
| [记忆系统](modules/memory-system.md) | 记忆管理系统 | Context RAM, Vector DB, Graph DB |
| [技能库](modules/skill-library.md) | 技能库管理 | 技能注册，自我写入，评估 |
| [沙盒环境](modules/sandbox.md) | 沙盒环境 | 模拟器，物理引擎 |
| [强化学习](modules/rl-module.md) | 强化学习模块 | 动作策略，假设学习 |
| [知识图谱](modules/knowledge-graph.md) | 知识图谱 | 因果链，技能依赖图 |

### 优化参考

性能优化相关参考

| 文档 | 描述 | 用途 |
|------|------|------|
| [优化目录](optimization/optimization-catalog.md) | 优化项目清单 | 查看所有优化项 |
| [性能报告](optimization/performance-report.md) | 性能优化成果报告 | 了解优化效果 |

---

## 🔍 快速查找

### 按需求查找

| 需求 | 推荐文档 |
|------|----------|
| 查看API接口 | [API参考](api/api-reference.md) |
| 配置LLM模型 | [模型配置](api/model-configuration.md) |
| 了解模块功能 | [模块参考](modules/) |
| 查看性能数据 | [性能报告](optimization/performance-report.md) |
| 查看优化清单 | [优化目录](optimization/optimization-catalog.md) |

### 按模块查找

| 模块关键词 | 对应文档 |
|------------|----------|
| Inner Loop, 内循环, 感知执行 | [inner-loop.md](modules/inner-loop.md) |
| Middle Loop, 中循环, 反思学习 | [middle-loop.md](modules/middle-loop.md) |
| Outer Loop, 外循环, 进化优化 | [outer-loop.md](modules/outer-loop.md) |
| Memory, 记忆, Context RAM, Vector DB | [memory-system.md](modules/memory-system.md) |
| Skill, 技能, 注册, 自我写入 | [skill-library.md](modules/skill-library.md) |
| Sandbox, 沙盒, 模拟器 | [sandbox.md](modules/sandbox.md) |
| RL, 强化学习, 动作策略 | [rl-module.md](modules/rl-module.md) |
| Knowledge Graph, 知识图谱, 因果链 | [knowledge-graph.md](modules/knowledge-graph.md) |

---

## 📖 文档结构

每个模块参考文档包含以下章节：

1. **模块概述** - 功能简介和定位
2. **核心功能** - 主要功能说明
3. **系统架构** - 模块架构图
4. **接口规范** - API接口定义
5. **使用示例** - 代码示例
6. **配置参数** - 参数说明
7. **性能指标** - 性能数据
8. **相关文档** - 关联文档链接

---

## 💡 使用建议

- **按需查阅**: 不需要从头到尾阅读，按需查找
- **关注版本**: 注意文档版本和代码版本的对应
- **验证信息**: 实际使用时验证文档信息的准确性
- **反馈错误**: 发现文档错误及时反馈

---

## 📖 相关资源

- [Tutorial教程](../tutorials/) - 学习基础知识
- [How-to指南](../how-to/) - 解决具体问题
- [Explanation说明](../explanation/) - 理解原理
