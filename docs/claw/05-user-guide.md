# 用户操作手册

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 1. CLI 命令概览

### 1.1 命令结构

```bash
prome-claw [全局选项] <命令> [子命令] [命令选项]
```

### 1.2 全局选项

| 选项 | 简写 | 描述 |
|------|------|------|
| `--version` | `-v` | 显示版本信息 |
| `--help` | `-h` | 显示帮助信息 |
| `--config` | `-c` | 指定配置文件路径 |
| `--verbose` | | 详细输出模式 |

### 1.3 命令列表

| 命令 | 子命令 | 描述 |
|------|--------|------|
| `init` | - | 初始化配置 |
| `doctor` | - | 健康检查 |
| `server` | start/stop | 服务管理 |
| `vision` | capture/camera | 视觉识别 |
| `browser` | run | 浏览器自动化 |
| `browser-slow` | run | 慢速浏览器自动化 |
| `intelligent` | run | 智能自动化 |

---

## 2. 初始化配置

### 2.1 交互式初始化

```bash
prome-claw init
```

**交互流程**:

```
? LLM Provider (默认: zhipu): zhipu
? LLM Model (默认: glm-4-flash): glm-4-flash
? Vision Model (默认: glm-4v-flash): glm-4v-flash
? Max Tokens (默认: 4096): 4096
? Temperature (默认: 0.7): 0.7
? Enable Thinking Mode (默认: true): true

✓ 配置文件已生成: prome.config.yaml
✓ 环境变量文件已生成: .env
```

### 2.2 非交互式初始化

```bash
prome-claw init --no-interactive \
  --provider zhipu \
  --model glm-4-flash \
  --vision-model glm-4v-flash
```

---

## 3. 健康检查

### 3.1 基础检查

```bash
prome-claw doctor
```

**输出示例**:

```
PromeClaw Health Check
======================

✓ Python version: 3.11.5
✓ Dependencies installed: 45 packages
✓ Configuration valid
✓ LLM API accessible (zhipu)
✓ Memory system initialized
✓ Vision module ready

All checks passed!
```

### 3.2 详细检查

```bash
# 检查 SLA 合规
prome-claw doctor --check-sla

# 检查安全配置
prome-claw doctor --check-safety

# 检查熔断器状态
prome-claw doctor --check-circuit-breaker
```

---

## 4. 服务管理

### 4.1 启动服务

```bash
# 前台启动
prome-claw server start

# 后台启动
prome-claw server start --daemon

# 指定端口
prome-claw server start --port 8000

# 指定配置文件
prome-claw server start --config /path/to/config.yaml
```

### 4.2 停止服务

```bash
# 停止服务
prome-claw server stop

# 强制停止
prome-claw server stop --force
```

### 4.3 查看状态

```bash
prome-claw server status
```

**输出示例**:

```
PromeClaw Server Status
=======================
State: RUNNING
Uptime: 2h 30m 15s
Current Phase: inner
Pending Tasks: 0
Active Connections: 3

Components:
  - scheduler: healthy
  - proxy_manager: healthy
  - plugin_manager: healthy (5 plugins)
  - memory: healthy
  - metrics: healthy
```

---

## 5. 视觉识别

### 5.1 屏幕截图分析

#### 全屏截图

```bash
prome-claw vision capture --full --prompt "描述这张图片的内容"
```

**输出示例**:

```json
{
  "status": "success",
  "image_info": {
    "source_type": "screen_capture",
    "capture_region": null
  },
  "analysis": {
    "classification": {
      "main_category": "desktop",
      "sub_category": "screenshot",
      "confidence": 92
    },
    "key_information": [
      {
        "type": "text",
        "content": "Windows 桌面截图",
        "confidence": 88
      }
    ],
    "overall_confidence": 90,
    "description": "这是一张 Windows 桌面截图...",
    "tags": ["桌面", "截图", "Windows"]
  },
  "processing_time_ms": 1523
}
```

#### 区域截图

```bash
# 指定区域坐标
prome-claw vision capture --region 100,100,800,600 --prompt "识别图片中的文字"

# 交互式区域选择
prome-claw vision capture --select --prompt "分析选中的区域"
```

### 5.2 摄像头采集

#### 列出摄像头

```bash
prome-claw vision camera --list
```

**输出示例**:

```
Available Cameras:
==================
[0] USB Camera (1280x720)
[1] Integrated Camera (640x480)
```

#### 预览并捕获

```bash
# 启动预览（按空格捕获，按 Q 退出）
prome-claw vision camera --preview --prompt "识别面前的物体"

# 指定摄像头
prome-claw vision camera --device 0 --preview --prompt "读取条形码"

# 直接捕获（无预览）
prome-claw vision camera --capture --prompt "分析文档"
```

### 5.3 输出格式

```bash
# JSON 格式（默认）
prome-claw vision capture --full --prompt "..." --output json

# 保存到文件
prome-claw vision capture --full --prompt "..." --output-file result.json
```

---

## 6. 浏览器自动化

### 6.1 脚本格式

**文件路径**: `automation_script.json`

```json
{
  "name": "示例自动化脚本",
  "description": "打开网站并截图",
  "actions": [
    {
      "type": "browser_open",
      "url": "https://www.example.com",
      "wait": 2
    },
    {
      "type": "mouse_click",
      "x": 500,
      "y": 300,
      "button": "left",
      "wait": 1
    },
    {
      "type": "keyboard_type",
      "text": "Hello World",
      "interval": 0.05,
      "wait": 0.5
    },
    {
      "type": "keyboard_hotkey",
      "keys": ["ctrl", "a"],
      "wait": 0.3
    },
    {
      "type": "screenshot",
      "path": "result.png"
    }
  ]
}
```

### 6.2 执行脚本

```bash
# 执行自动化脚本
prome-claw browser run --script automation_script.json

# 慢速执行（每步暂停）
prome-claw browser-slow run --script automation_script.json
```

### 6.3 动作类型

| 动作类型 | 参数 | 描述 |
|----------|------|------|
| `browser_open` | `url`, `browser_path` | 打开浏览器/URL |
| `browser_navigate` | `url` | 导航到 URL |
| `mouse_move` | `x`, `y`, `duration` | 移动鼠标 |
| `mouse_click` | `x`, `y`, `button`, `clicks` | 点击 |
| `mouse_scroll` | `clicks`, `x`, `y` | 滚动 |
| `keyboard_type` | `text`, `interval` | 输入文本 |
| `keyboard_press` | `key` | 按键 |
| `keyboard_hotkey` | `keys` | 组合键 |
| `wait` | `seconds` | 等待 |
| `screenshot` | `path` | 截图 |

---

## 7. 智能自动化

### 7.1 任务执行

```bash
# 执行智能任务
prome-claw intelligent run --task "打开B站并搜索Python教程"

# 指定配置
prome-claw intelligent run --task "..." --config custom.yaml

# 详细输出
prome-claw intelligent run --task "..." --verbose
```

### 7.2 执行流程

```
1. Inner Loop: 分析任务 → 规划动作 → 执行 → 反馈
2. 如果失败 → Middle Loop: 分析错误 → 生成假设
3. 如果有假设 → Outer Loop: 验证假设 → 生成新技能
4. 重试任务
```

### 7.3 输出示例

```
PromeClaw Intelligent Automation
=================================

Task: 打开B站并搜索Python教程

[Inner Loop] Analyzing task...
[Inner Loop] Planning actions...
[Inner Loop] Executing: browser_open(https://www.bilibili.com)
[Inner Loop] Executing: mouse_click(500, 200)
[Inner Loop] Executing: keyboard_type(Python教程)
[Inner Loop] Executing: keyboard_press(enter)
[Inner Loop] Success: Task completed

Result:
  - Browser opened: https://www.bilibili.com
  - Search query: Python教程
  - Screenshot saved: bilibili_result.png

Duration: 5.2s
```

---

## 8. 配置管理

### 8.1 查看配置

```bash
# 查看当前配置
prome-claw config show

# 查看特定配置项
prome-claw config get llm.model
```

### 8.2 修改配置

```bash
# 设置配置项
prome-claw config set llm.temperature 0.5

# 重新加载配置（热加载）
prome-claw config reload
```

---

## 9. 日志管理

### 9.1 查看日志

```bash
# 查看最新日志
prome-claw logs --tail 100

# 实时日志
prome-claw logs --follow

# 过滤日志
prome-claw logs --level ERROR
```

### 9.2 日志级别

| 级别 | 描述 |
|------|------|
| DEBUG | 详细调试信息 |
| INFO | 一般信息 |
| WARNING | 警告信息 |
| ERROR | 错误信息 |
| CRITICAL | 严重错误 |

---

## 10. 快捷键参考

### 10.1 视觉模块

| 快捷键 | 功能 |
|--------|------|
| `Space` | 捕获当前帧 |
| `Q` | 退出预览 |
| `Esc` | 取消区域选择 |

### 10.2 自动化模块

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+C` | 终止执行 |
| `Ctrl+Z` | 暂停执行 |

---

## 11. 示例场景

### 11.1 场景一：自动化测试

```bash
# 1. 初始化
prome-claw init

# 2. 创建测试脚本
cat > test_login.json << EOF
{
  "actions": [
    {"type": "browser_open", "url": "https://example.com/login"},
    {"type": "wait", "seconds": 2},
    {"type": "keyboard_type", "text": "user@example.com"},
    {"type": "keyboard_press", "key": "tab"},
    {"type": "keyboard_type", "text": "password123"},
    {"type": "keyboard_press", "key": "enter"},
    {"type": "wait", "seconds": 3},
    {"type": "screenshot", "path": "login_result.png"}
  ]
}
EOF

# 3. 执行
prome-claw browser run --script test_login.json
```

### 11.2 场景二：视觉分析

```bash
# 1. 截取屏幕区域
prome-claw vision capture --select --prompt "提取图片中的所有文字" --output-file ocr_result.json

# 2. 摄像头扫描文档
prome-claw vision camera --preview --prompt "扫描并识别文档内容"
```

### 11.3 场景三：智能任务

```bash
# 复杂任务自动化
prome-claw intelligent run --task "打开淘宝，搜索'机械键盘'，按价格排序，截取前5个商品"
```
