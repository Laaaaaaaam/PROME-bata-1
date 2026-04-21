# 常见问题解答

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 1. 安装与配置

### Q1.1: 安装时提示依赖冲突怎么办？

**问题**: `pip install` 时提示依赖版本冲突。

**解决方案**:

```bash
# 使用虚拟环境隔离
python -m venv venv
source venv/bin/activate  # Linux/macOS
.\venv\Scripts\activate   # Windows

# 清理缓存重新安装
pip cache purge
pip install --no-cache-dir -e ./prome-claw
```

---

### Q1.2: 如何获取智谱 AI API Key？

**步骤**:

1. 访问 [智谱 AI 开放平台](https://open.bigmodel.cn/)
2. 注册/登录账号
3. 进入「API Keys」页面
4. 点击「创建 API Key」
5. 复制 Key 到 `.env` 文件

```bash
# .env
llm_api_key=your_zhipu_api_key_here
```

---

### Q1.3: 配置文件优先级是什么？

**优先级顺序**（从高到低）:

1. 命令行参数 `--config`
2. 环境变量
3. `.env` 文件
4. `prome.config.yaml` 文件
5. 默认值

---

### Q1.4: 如何切换 LLM 模型？

**方法一**: 修改配置文件

```yaml
llm:
  profiles:
    - provider: zhipu
      model: glm-4.7-flash  # 修改模型名称
      priority: 0
```

**方法二**: 环境变量

```bash
export LLM_MODEL=glm-4.7-flash
```

**方法三**: 命令行

```bash
prome-claw server start --model glm-4.7-flash
```

---

## 2. 运行与使用

### Q2.1: 服务启动后无法访问怎么办？

**排查步骤**:

```bash
# 1. 检查服务状态
prome-claw server status

# 2. 检查端口占用
netstat -an | grep 8000  # Linux/macOS
netstat -an | findstr 8000  # Windows

# 3. 检查防火墙
# Linux
sudo ufw allow 8000

# Windows
netsh advfirewall firewall add rule name="PromeClaw" dir=in action=allow port=8000 protocol=tcp

# 4. 检查日志
tail -f logs/prome-claw.log
```

---

### Q2.2: LLM 调用超时怎么办？

**可能原因**:
- 网络问题
- API 限流
- 请求过大

**解决方案**:

```yaml
# 增加超时时间
llm:
  timeout_seconds: 60

# 启用缓存减少调用
llm:
  cache:
    enabled: true
    l1_maxsize: 2000

# 启用 Failover
llm:
  failover_enabled: true
  profiles:
    - provider: zhipu
      model: glm-4-flash
      priority: 0
    - provider: zhipu
      model: glm-4.7-flash
      priority: 1
```

---

### Q2.3: 视觉识别返回空结果怎么办？

**可能原因**:
- 图像格式不支持
- 图像过大
- API Key 无效

**解决方案**:

```bash
# 1. 检查图像格式
# 支持格式: PNG, JPEG, WebP

# 2. 检查图像大小
# 最大: 10MB, 4096x4096

# 3. 检查 API Key
prome-claw doctor --check-llm

# 4. 查看详细错误
prome-claw vision capture --full --prompt "..." --verbose
```

---

### Q2.4: 浏览器自动化无法点击元素怎么办？

**可能原因**:
- 坐标不正确
- 页面未加载完成
- 元素被遮挡

**解决方案**:

```json
{
  "actions": [
    {"type": "browser_open", "url": "https://example.com"},
    {"type": "wait", "seconds": 3},
    {"type": "mouse_click", "x": 500, "y": 300, "wait": 1}
  ]
}
```

**调试方法**:

```bash
# 使用慢速模式观察
prome-claw browser-slow run --script script.json

# 先截图确认坐标
prome-claw vision capture --full --prompt "找出登录按钮的位置"
```

---

## 3. 性能优化

### Q3.1: 如何提高响应速度？

**优化方案**:

```yaml
# 1. 启用缓存
llm:
  cache:
    enabled: true
    l1_maxsize: 2000

# 2. 启用并行处理
engine:
  enable_parallel: true
  max_concurrent_tasks: 8

# 3. 减少迭代次数
engine:
  max_inner_iterations: 5

# 4. 使用更快的模型
llm:
  profiles:
    - provider: zhipu
      model: glm-4-flash  # 比 glm-4 更快
```

---

### Q3.2: 内存占用过高怎么办？

**解决方案**:

```yaml
# 1. 限制缓存大小
cache_l1_size: 500

# 2. 限制记忆存储
memory:
  context_ram:
    max_size: 50

# 3. 启用量化
embedding:
  quantized: true

# 4. 定期清理
prome-claw memory clear --before 7d
```

---

### Q3.3: 如何监控性能指标？

**方案一**: Prometheus + Grafana

```yaml
monitor:
  backend: prometheus
  prometheus:
    port: 9090
```

```bash
# 访问指标
curl http://localhost:9090/metrics
```

**方案二**: 日志分析

```bash
# 查看性能日志
prome-claw logs --level INFO | grep "duration"
```

---

## 4. 错误处理

### Q4.1: 错误码 VISION_007 是什么意思？

**错误码**: `VISION_007`

**描述**: 模型调用超时

**原因**: LLM API 响应时间超过配置的超时时间

**解决方案**:

```yaml
vision:
  timeout_seconds: 60  # 增加超时时间
  retry_count: 2       # 增加重试次数
```

---

### Q4.2: 错误码 AUTH_002 是什么意思？

**错误码**: `AUTH_002`

**描述**: Token 过期

**原因**: OAuth2/JWT Token 已过期

**解决方案**:

```bash
# 刷新 Token
prome-claw auth refresh

# 或重新认证
prome-claw auth login
```

---

### Q4.3: 如何查看详细错误日志？

```bash
# 设置日志级别
export LOG_LEVEL=DEBUG

# 查看详细日志
prome-claw logs --level DEBUG --tail 100

# 保存日志到文件
prome-claw logs --output error.log
```

---

## 5. 功能使用

### Q5.1: 如何批量处理多张图片？

**方法一**: CLI 脚本

```bash
for img in images/*.png; do
  prome-claw vision capture --file "$img" --prompt "分析图片" --output "results/$(basename $img).json"
done
```

**方法二**: API 批量接口

```python
import asyncio
from prome_claw.client import PromeClawClient

async def batch_analyze():
    client = PromeClawClient(api_key="your_key")
    
    images = ["img1.png", "img2.png", "img3.png"]
    results = await client.vision.batch_analyze(
        images=images,
        prompt="分析图片内容",
        max_concurrent=4
    )
    
    for result in results:
        print(f"Image: {result.image_info.source_type}")
        print(f"Classification: {result.analysis.classification.main_category}")

asyncio.run(batch_analyze())
```

---

### Q5.2: 如何自定义技能？

**步骤**:

1. 创建技能文件

```python
# custom_skill.py
def my_custom_action(context: dict) -> dict:
    """自定义技能描述"""
    # 技能逻辑
    return {"success": True, "result": "执行完成"}
```

2. 注册技能

```bash
prome-claw skill register --file custom_skill.py --name my_custom_action
```

3. 使用技能

```bash
prome-claw intelligent run --task "使用 my_custom_action 处理数据"
```

---

### Q5.3: 如何导出历史记录？

```bash
# 导出为 JSON
prome-claw history export --format json --output history.json

# 导出为 CSV
prome-claw history export --format csv --output history.csv

# 按日期导出
prome-claw history export --from 2026-04-01 --to 2026-04-11
```

---

## 6. 部署运维

### Q6.1: 如何设置开机自启动？

**Linux (systemd)**:

```bash
# 创建服务文件
sudo cp scripts/promeclaw.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable promeclaw
sudo systemctl start promeclaw
```

**macOS (launchd)**:

```bash
# 创建 plist 文件
cp scripts/com.promeclaw.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.promeclaw.plist
```

**Windows (任务计划)**:

```powershell
# 创建任务
schtasks /create /tn "PromeClaw" /tr "prome-claw server start" /sc onstart
```

---

### Q6.2: 如何备份数据？

```bash
# 备份配置和数据
tar -czvf promeclaw_backup.tar.gz \
  prome.config.yaml \
  .env \
  data/ \
  logs/

# 恢复备份
tar -xzvf promeclaw_backup.tar.gz
```

---

### Q6.3: 如何升级版本？

```bash
# 1. 备份配置
cp prome.config.yaml prome.config.yaml.bak
cp .env .env.bak

# 2. 升级
pip install --upgrade prome-claw

# 3. 检查兼容性
prome-claw doctor --check-config

# 4. 如有需要，迁移配置
prome-claw config migrate
```

---

## 7. 其他问题

### Q7.1: 支持哪些操作系统？

| 操作系统 | 支持状态 | 备注 |
|----------|----------|------|
| Windows 10/11 | ✅ 完全支持 | 推荐 Windows 11 |
| macOS 10.15+ | ✅ 完全支持 | 需要 Python 3.9+ |
| Ubuntu 18.04+ | ✅ 完全支持 | 推荐 Ubuntu 22.04 |
| CentOS 7+ | ⚠️ 部分支持 | 需要额外配置 |

---

### Q7.2: 支持哪些 LLM 提供商？

| 提供商 | 支持状态 | 模型示例 |
|--------|----------|----------|
| 智谱 AI | ✅ 完全支持 | glm-4-flash, glm-4v-flash |
| OpenAI | ✅ 支持 | gpt-4, gpt-4-vision |
| 其他 | ⚠️ 需适配 | 需实现 IProxyManager 接口 |

---

### Q7.3: 如何获取技术支持？

1. **文档**: 查看 [docs/claw/](./) 目录下的完整文档
2. **问题反馈**: [GitHub Issues](https://github.com/your-org/promeclaw/issues)
3. **社区讨论**: [GitHub Discussions](https://github.com/your-org/promeclaw/discussions)
