# PromeClaw 项目档案

> **版本**: v1.0.0 | **更新日期**: 2026-04-11 | **文档状态**: 正式发布

---

## 文档导航

| 文档 | 描述 | 路径 |
|------|------|------|
| [项目概述](./01-overview.md) | 背景、目标与价值定位 | [查看](./01-overview.md) |
| [核心功能模块](./02-modules.md) | 模块详细说明与交互关系 | [查看](./02-modules.md) |
| [技术架构设计](./03-architecture.md) | 系统架构图与技术栈选型 | [查看](./03-architecture.md) |
| [安装部署指南](./04-installation.md) | 环境依赖与配置步骤 | [查看](./04-installation.md) |
| [用户操作手册](./05-user-guide.md) | 功能操作流程与界面说明 | [查看](./05-user-guide.md) |
| [API接口文档](./06-api-reference.md) | 接口定义与参数说明 | [查看](./06-api-reference.md) |
| [常见问题解答](./07-faq.md) | FAQ | [查看](./07-faq.md) |
| [故障排除方法](./08-troubleshooting.md) | 问题诊断与解决方案 | [查看](./08-troubleshooting.md) |

---

## 快速开始

```bash
# 克隆项目
git clone https://github.com/your-org/promeclaw.git
cd promeclaw

# 安装依赖
pip install -e ./prome-claw

# 初始化配置
prome-claw init

# 健康检查
prome-claw doctor

# 启动服务
prome-claw server start
```

---

## 项目简介

PromeClaw 是一个**自进化智能体框架**，采用三环进化架构（Inner Loop / Middle Loop / Outer Loop），具备以下核心能力：

- **秒级响应**：Inner Loop 快速执行任务并收集反馈
- **分钟级反思**：Middle Loop 分析失败原因并生成改进假设
- **小时级跃迁**：Outer Loop 验证假设并自动生成新技能
- **视觉理解**：集成 glm-4v-flash 视觉模型，支持屏幕截图和摄像头输入
- **智能自动化**：浏览器自动化、鼠标键盘控制

---

## 联系方式

- **项目地址**: https://github.com/your-org/promeclaw
- **问题反馈**: https://github.com/your-org/promeclaw/issues
