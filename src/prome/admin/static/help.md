## 何时手动蒸馏

- 房间 explored 卡 85% 超过 2 分钟无变化 → 点 L1
- Boss 战刚结束想立即固化策略 → 点 L2

## 自动结束建议

- 菜单测试: RATIO 1.0
- 完整一局: SESSION
- 压力测试: TIME 600 + 循环 10

## 安全说明

- 仅允许启动 PROME_ALLOWED_EXE 路径下的可执行文件
- 默认允许路径: C:/Games
- 通过环境变量自定义: PROME_ALLOWED_EXE=C:/Games;D:/Programs

## 循环模式

- 启用循环进行自动化测试
- 循环次数: 迭代次数 (1-100)
- 循环延迟: 每次迭代间隔秒数
