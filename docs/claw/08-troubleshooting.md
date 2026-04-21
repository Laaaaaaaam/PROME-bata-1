# 故障排除方法

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 1. 诊断工具

### 1.1 健康检查命令

```bash
# 完整健康检查
prome-claw doctor

# 检查特定组件
prome-claw doctor --check-llm
prome-claw doctor --check-memory
prome-claw doctor --check-vision
prome-claw doctor --check-sla
prome-claw doctor --check-safety
```

### 1.2 日志查看

```bash
# 查看最新日志
prome-claw logs --tail 100

# 实时日志
prome-claw logs --follow

# 按级别过滤
prome-claw logs --level ERROR

# 按时间过滤
prome-claw logs --from "2026-04-11 10:00:00" --to "2026-04-11 12:00:00"

# 导出日志
prome-claw logs --output debug.log
```

### 1.3 状态检查

```bash
# 服务状态
prome-claw server status

# 组件状态
prome-claw status --components

# 资源使用
prome-claw status --resources
```

---

## 2. 常见故障排查

### 2.1 服务无法启动

#### 症状

```
Error: Failed to start server
```

#### 排查步骤

```bash
# 1. 检查端口占用
netstat -an | grep 8000

# 2. 检查配置文件
prome-claw doctor --check-config

# 3. 检查依赖
prome-claw doctor --check-deps

# 4. 检查权限
ls -la data/ logs/

# 5. 查看详细错误
prome-claw server start --verbose
```

#### 常见原因与解决方案

| 原因 | 解决方案 |
|------|----------|
| 端口被占用 | `prome-claw server start --port 8001` |
| 配置文件错误 | 检查 YAML 语法 |
| 权限不足 | `chmod -R 755 data/ logs/` |
| 依赖缺失 | `pip install -r requirements.txt` |

---

### 2.2 LLM 调用失败

#### 症状

```
Error: LLM API call failed: Connection timeout
```

#### 排查步骤

```bash
# 1. 检查 API Key
echo $ZHIPU_API_KEY

# 2. 测试 API 连接
curl -H "Authorization: Bearer $ZHIPU_API_KEY" \
  https://open.bigmodel.cn/api/paas/v4/models

# 3. 检查网络
ping open.bigmodel.cn

# 4. 检查配置
prome-claw config get llm

# 5. 测试调用
prome-claw intelligent run --task "你好" --verbose
```

#### 常见原因与解决方案

| 原因 | 解决方案 |
|------|----------|
| API Key 无效 | 重新生成 Key |
| 网络问题 | 检查代理设置 |
| 限流 | 等待或升级套餐 |
| 超时 | 增加超时配置 |

```yaml
llm:
  timeout_seconds: 60
  retry_count: 3
```

---

### 2.3 视觉识别失败

#### 症状

```
Error: VISION_007 - Model timeout
```

#### 排查步骤

```bash
# 1. 检查视觉模型配置
prome-claw config get vision

# 2. 测试视觉 API
prome-claw vision capture --full --prompt "测试" --verbose

# 3. 检查图像格式
file image.png

# 4. 检查图像大小
ls -lh image.png

# 5. 查看错误详情
prome-claw logs --level ERROR | grep VISION
```

#### 常见原因与解决方案

| 错误码 | 原因 | 解决方案 |
|--------|------|----------|
| VISION_001 | 格式不支持 | 转换为 PNG/JPEG |
| VISION_002 | 尺寸超限 | 缩放图像 |
| VISION_007 | 超时 | 增加超时配置 |
| VISION_008 | API 错误 | 检查 API Key |

---

### 2.4 浏览器自动化失败

#### 症状

```
Error: Mouse click failed - element not found
```

#### 排查步骤

```bash
# 1. 使用慢速模式观察
prome-claw browser-slow run --script test.json

# 2. 截图确认
prome-claw vision capture --full --prompt "找出页面元素位置"

# 3. 检查脚本语法
cat test.json | python -m json.tool

# 4. 查看执行日志
prome-claw logs --level DEBUG | grep automation
```

#### 常见原因与解决方案

| 原因 | 解决方案 |
|------|----------|
| 坐标错误 | 使用视觉识别确认坐标 |
| 页面未加载 | 增加等待时间 |
| 元素被遮挡 | 滚动页面后再点击 |
| 浏览器崩溃 | 重启浏览器 |

---

### 2.5 记忆系统故障

#### 症状

```
Error: Failed to store experience - ChromaDB connection failed
```

#### 排查步骤

```bash
# 1. 检查 ChromaDB 状态
prome-claw doctor --check-memory

# 2. 检查数据目录
ls -la data/chroma_db/

# 3. 检查磁盘空间
df -h

# 4. 测试记忆存储
prome-claw memory test

# 5. 查看详细错误
prome-claw logs --level ERROR | grep memory
```

#### 常见原因与解决方案

| 原因 | 解决方案 |
|------|----------|
| 数据目录不存在 | `mkdir -p data/chroma_db` |
| 权限问题 | `chmod -R 755 data/` |
| 磁盘空间不足 | 清理磁盘 |
| 数据损坏 | 重建索引 |

```bash
# 重建记忆索引
prome-claw memory rebuild
```

---

### 2.6 性能问题

#### 症状

- 响应时间过长
- 内存占用过高
- CPU 使用率 100%

#### 排查步骤

```bash
# 1. 检查资源使用
prome-claw status --resources

# 2. 检查 SLA 合规
prome-claw doctor --check-sla

# 3. 查看性能指标
curl http://localhost:9090/metrics | grep prome_

# 4. 分析慢请求
prome-claw logs | grep "duration_ms" | sort -t: -k2 -n | tail -20

# 5. 检查并发情况
prome-claw status --connections
```

#### 优化方案

```yaml
# 减少并发
engine:
  max_concurrent_tasks: 2

# 启用缓存
llm:
  cache:
    enabled: true
    l1_maxsize: 2000

# 限制内存
memory:
  context_ram:
    max_size: 50
```

---

## 3. 日志分析

### 3.1 日志级别说明

| 级别 | 描述 | 示例 |
|------|------|------|
| DEBUG | 详细调试信息 | 变量值、函数调用 |
| INFO | 一般信息 | 任务开始、完成 |
| WARNING | 警告信息 | 重试、降级 |
| ERROR | 错误信息 | 异常、失败 |
| CRITICAL | 严重错误 | 系统崩溃 |

### 3.2 关键日志模式

```bash
# 查找错误日志
prome-claw logs --level ERROR

# 查找超时日志
prome-claw logs | grep -i timeout

# 查找特定任务日志
prome-claw logs | grep "task_id: 550e8400"

# 查找性能问题
prome-claw logs | grep "duration_ms" | awk -F: '$2 > 5000'
```

### 3.3 日志文件位置

| 文件 | 描述 |
|------|------|
| `logs/prome-claw.log` | 主日志 |
| `logs/vision.log` | 视觉模块日志 |
| `logs/automation.log` | 自动化模块日志 |
| `logs/metrics.jsonl` | 指标日志 |

---

## 4. 数据恢复

### 4.1 配置恢复

```bash
# 从备份恢复
cp prome.config.yaml.bak prome.config.yaml
cp .env.bak .env

# 重启服务
prome-claw server restart
```

### 4.2 数据恢复

```bash
# 从备份恢复数据
tar -xzvf promeclaw_backup.tar.gz

# 重建索引
prome-claw memory rebuild

# 验证数据完整性
prome-claw doctor --check-memory
```

### 4.3 清理数据

```bash
# 清理缓存
prome-claw cache clear

# 清理历史记录
prome-claw history clear --before 30d

# 完全重置
prome-claw reset --confirm
```

---

## 5. 紧急处理

### 5.1 服务无响应

```bash
# 1. 强制停止
prome-claw server stop --force

# 2. 检查进程
ps aux | grep prome-claw

# 3. 杀死残留进程
kill -9 $(pgrep -f prome-claw)

# 4. 清理锁文件
rm -f /tmp/prome-claw.lock

# 5. 重启服务
prome-claw server start
```

### 5.2 内存溢出

```bash
# 1. 检查内存使用
free -h

# 2. 清理缓存
prome-claw cache clear

# 3. 重启服务
prome-claw server restart

# 4. 限制内存
# 在配置中设置
memory:
  context_ram:
    max_size: 50
```

### 5.3 磁盘空间不足

```bash
# 1. 检查磁盘使用
df -h

# 2. 清理日志
rm -f logs/*.log.*

# 3. 清理缓存
prome-claw cache clear

# 4. 清理旧数据
prome-claw history clear --before 7d
```

---

## 6. 联系支持

### 6.1 收集诊断信息

```bash
# 生成诊断报告
prome-claw doctor --report > diagnosis.txt

# 收集日志
tar -czvf support_logs.tar.gz logs/

# 收集配置（脱敏）
prome-claw config export --anonymize > config_anonymized.yaml
```

### 6.2 提交问题

提交问题时请包含：

1. 诊断报告 (`diagnosis.txt`)
2. 错误日志片段
3. 复现步骤
4. 环境信息（操作系统、Python 版本）

### 6.3 问题模板

```markdown
## 问题描述
[简要描述问题]

## 复现步骤
1. ...
2. ...
3. ...

## 预期结果
[描述预期行为]

## 实际结果
[描述实际行为]

## 环境信息
- 操作系统: 
- Python 版本: 
- PromeClaw 版本: 

## 日志片段
```
[粘贴相关日志]
```
```
