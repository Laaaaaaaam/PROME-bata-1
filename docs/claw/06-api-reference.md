# API 接口文档

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 1. API 概述

### 1.1 基础信息

| 项目 | 值 |
|------|-----|
| 基础 URL | `http://localhost:8000/api/v1` |
| 认证方式 | API Key / Bearer Token |
| 内容类型 | `application/json` |
| 字符编码 | `UTF-8` |

### 1.2 认证

```http
Authorization: Bearer <your_api_key>
```

或

```http
X-API-Key: <your_api_key>
```

---

## 2. 核心接口

### 2.1 任务提交

**POST** `/tasks`

提交任务到引擎执行。

#### 请求参数

```json
{
  "goal": "string",           // 任务目标（必填）
  "context": {                // 任务上下文（可选）
    "key": "value"
  },
  "priority": 0.5             // 优先级 0-1（可选，默认 0.5）
}
```

#### 响应

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "created_at": "2026-04-11T10:00:00Z"
}
```

#### 示例

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_api_key" \
  -d '{
    "goal": "打开B站并搜索Python教程",
    "context": {
      "browser": "chrome"
    },
    "priority": 0.8
  }'
```

---

### 2.2 获取任务结果

**GET** `/tasks/{task_id}`

获取任务执行结果。

#### 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| `task_id` | string (UUID) | 任务 ID |

#### 响应

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "success": true,
  "result": {
    "browser_opened": "https://www.bilibili.com",
    "search_query": "Python教程",
    "screenshot": "result.png"
  },
  "loop_phase": "inner",
  "duration_ms": 5234.5,
  "completed_at": "2026-04-11T10:00:05Z"
}
```

#### 示例

```bash
curl -X GET http://localhost:8000/api/v1/tasks/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer your_api_key"
```

---

### 2.3 健康检查

**GET** `/health`

检查服务健康状态。

#### 响应

```json
{
  "status": "healthy",
  "state": "running",
  "uptime_seconds": 3600.5,
  "current_phase": "inner",
  "pending_results": 0,
  "components": {
    "scheduler": "healthy",
    "proxy_manager": {
      "status": "healthy",
      "active_profile": "glm-4-flash"
    },
    "plugin_manager": {
      "status": "healthy",
      "plugin_count": 5
    },
    "memory": "healthy",
    "metrics": "healthy"
  },
  "sla_compliance": {
    "inner_loop_response": true,
    "memory_ram_latency": true,
    "llm_cache_hit": true
  }
}
```

#### 示例

```bash
curl -X GET http://localhost:8000/api/v1/health
```

---

## 3. 视觉接口

### 3.1 图像分析

**POST** `/vision/analyze`

分析图像内容。

#### 请求参数

```json
{
  "image": "base64_encoded_image",  // Base64 编码的图像（必填）
  "prompt": "描述这张图片",          // 分析提示词（必填）
  "source_type": "upload"           // 来源类型（可选）：upload | screen | camera
}
```

#### 响应

```json
{
  "status": "success",
  "error_code": null,
  "timestamp": "2026-04-11T10:00:00Z",
  "processing_time_ms": 1523,
  "image_info": {
    "source_type": "upload",
    "image_size_bytes": 245678
  },
  "analysis": {
    "classification": {
      "main_category": "document",
      "sub_category": "chart",
      "confidence": 92
    },
    "key_information": [
      {
        "type": "text",
        "content": "2024年度销售报告",
        "position": {"x": 150, "y": 50, "width": 200, "height": 30},
        "confidence": 98
      }
    ],
    "overall_confidence": 91,
    "description": "这是一张2024年度销售报告的图表截图...",
    "tags": ["文档", "图表", "销售报告"]
  },
  "model_info": {
    "model": "glm-4v-flash",
    "tokens_used": {
      "prompt": 256,
      "completion": 512,
      "total": 768
    }
  },
  "cache_info": {
    "cache_hit": false,
    "cache_key": null
  }
}
```

#### 示例

```bash
# 将图片转为 Base64 并发送请求
IMAGE_BASE64=$(base64 -w 0 image.png)

curl -X POST http://localhost:8000/api/v1/vision/analyze \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_api_key" \
  -d "{
    \"image\": \"$IMAGE_BASE64\",
    \"prompt\": \"识别图片中的所有文字\"
  }"
```

---

### 3.2 屏幕截图分析

**POST** `/vision/capture`

截取屏幕并分析。

#### 请求参数

```json
{
  "prompt": "描述屏幕内容",       // 分析提示词（必填）
  "region": {                    // 截图区域（可选，默认全屏）
    "x": 100,
    "y": 100,
    "width": 800,
    "height": 600
  }
}
```

#### 响应

同 `/vision/analyze`

#### 示例

```bash
curl -X POST http://localhost:8000/api/v1/vision/capture \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_api_key" \
  -d '{
    "prompt": "提取屏幕上的所有文字",
    "region": {"x": 0, "y": 0, "width": 1920, "height": 1080}
  }'
```

---

## 4. 自动化接口

### 4.1 执行自动化脚本

**POST** `/automation/execute`

执行自动化动作序列。

#### 请求参数

```json
{
  "actions": [
    {
      "type": "browser_open",
      "url": "https://example.com",
      "wait": 2
    },
    {
      "type": "mouse_click",
      "x": 500,
      "y": 300,
      "button": "left"
    },
    {
      "type": "keyboard_type",
      "text": "Hello World"
    },
    {
      "type": "screenshot",
      "path": "result.png"
    }
  ]
}
```

#### 响应

```json
{
  "success": true,
  "total": 4,
  "success_count": 4,
  "failed_count": 0,
  "results": [
    {"index": 0, "action": "browser_open", "success": true},
    {"index": 1, "action": "mouse_click", "success": true},
    {"index": 2, "action": "keyboard_type", "success": true},
    {"index": 3, "action": "screenshot", "success": true}
  ],
  "duration_ms": 5234.5
}
```

#### 示例

```bash
curl -X POST http://localhost:8000/api/v1/automation/execute \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_api_key" \
  -d '{
    "actions": [
      {"type": "browser_open", "url": "https://example.com"},
      {"type": "wait", "seconds": 2},
      {"type": "screenshot", "path": "result.png"}
    ]
  }'
```

---

### 4.2 动作类型参考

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

## 5. 记忆接口

### 5.1 存储经验

**POST** `/memory/store`

存储执行经验到记忆系统。

#### 请求参数

```json
{
  "log": {
    "action_name": "browser_open",
    "success": true,
    "error_message": null,
    "execution_time_ms": 1234.5,
    "context": {
      "url": "https://example.com"
    }
  },
  "exp_type": "success"  // success | error | auto
}
```

#### 响应

```json
{
  "success": true,
  "stored_in": ["context_ram", "vector_db", "graph_db"]
}
```

---

### 5.2 检索相关经验

**POST** `/memory/retrieve`

检索相关经验。

#### 请求参数

```json
{
  "query": "浏览器打开失败",
  "top_k": 5,
  "include_graph": true
}
```

#### 响应

```json
{
  "ram": [
    {
      "log_id": "log_001",
      "action_name": "browser_open",
      "success": false,
      "error_message": "Connection timeout"
    }
  ],
  "vector": [
    {
      "id": "vec_001",
      "similarity": 0.85,
      "metadata": {
        "error_type": "timeout_error",
        "solution": "增加超时时间"
      }
    }
  ],
  "graph": [
    {
      "node_id": "node_001",
      "relationship": "CAUSED_BY",
      "related_node": "network_issue"
    }
  ]
}
```

---

## 6. 监控接口

### 6.1 获取指标

**GET** `/metrics`

获取 Prometheus 格式的监控指标。

#### 响应

```
# HELP prome_loop_duration_seconds Duration of each loop phase
# TYPE prome_loop_duration_seconds histogram
prome_loop_duration_seconds_bucket{phase="inner",le="0.01"} 10
prome_loop_duration_seconds_bucket{phase="inner",le="0.1"} 50
prome_loop_duration_seconds_bucket{phase="inner",le="1.0"} 95
prome_loop_duration_seconds_bucket{phase="inner",le="+Inf"} 100

# HELP prome_llm_call_total Total LLM calls
# TYPE prome_llm_call_total counter
prome_llm_call_total{provider="zhipu",model="glm-4-flash",cached="false"} 150

# HELP prome_error_total Total errors
# TYPE prome_error_total counter
prome_error_total{type="execution",severity="high",phase="inner"} 5
```

---

### 6.2 SLA 合规检查

**GET** `/metrics/sla`

获取 SLA 合规状态。

#### 响应

```json
{
  "inner_loop_response": {
    "compliant": true,
    "current_p99_ms": 850,
    "target_ms": 1000
  },
  "memory_ram_latency": {
    "compliant": true,
    "current_p99_ms": 8,
    "target_ms": 10
  },
  "llm_cache_hit_ratio": {
    "compliant": true,
    "current_ratio": 0.65,
    "target_ratio": 0.6
  }
}
```

---

## 7. 错误响应

### 7.1 错误格式

```json
{
  "error": {
    "code": "VISION_001",
    "message": "图像格式不支持：BMP",
    "details": {
      "category": "input_validation",
      "severity": "medium",
      "suggestion": "请使用 PNG、JPEG 或 WebP 格式的图片"
    }
  },
  "timestamp": "2026-04-11T10:00:00Z",
  "request_id": "req_550e8400"
}
```

### 7.2 错误码

| 错误码 | 类别 | 描述 |
|--------|------|------|
| `VISION_001` | 输入验证 | 图像格式不支持 |
| `VISION_002` | 输入验证 | 图像尺寸超限 |
| `VISION_007` | 模型错误 | 模型调用超时 |
| `VISION_008` | 模型错误 | 模型返回异常 |
| `TASK_001` | 任务错误 | 任务不存在 |
| `TASK_002` | 任务错误 | 任务超时 |
| `AUTH_001` | 认证错误 | 无效的 API Key |
| `AUTH_002` | 认证错误 | Token 过期 |
| `SYSTEM_001` | 系统错误 | 内存不足 |
| `SYSTEM_002` | 系统错误 | 服务不可用 |

---

## 8. SDK 示例

### 8.1 Python SDK

```python
from prome_claw.client import PromeClawClient

# 初始化客户端
client = PromeClawClient(
    base_url="http://localhost:8000",
    api_key="your_api_key"
)

# 提交任务
task = client.tasks.submit(
    goal="打开B站并搜索Python教程",
    context={"browser": "chrome"},
    priority=0.8
)
print(f"Task ID: {task.task_id}")

# 获取结果
result = client.tasks.get(task.task_id)
print(f"Success: {result.success}")
print(f"Duration: {result.duration_ms}ms")

# 视觉分析
with open("image.png", "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode()

analysis = client.vision.analyze(
    image=image_base64,
    prompt="识别图片中的所有文字"
)
print(f"Classification: {analysis.analysis.classification.main_category}")
```

### 8.2 JavaScript SDK

```javascript
const PromeClawClient = require('prome-claw-client');

const client = new PromeClawClient({
  baseUrl: 'http://localhost:8000',
  apiKey: 'your_api_key'
});

// 提交任务
const task = await client.tasks.submit({
  goal: '打开B站并搜索Python教程',
  priority: 0.8
});
console.log(`Task ID: ${task.task_id}`);

// 获取结果
const result = await client.tasks.get(task.task_id);
console.log(`Success: ${result.success}`);
```
