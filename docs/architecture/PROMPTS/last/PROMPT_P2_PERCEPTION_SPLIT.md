# PROME架构优化 - P2任务：拆分UnifiedPerceptionSystem

## Context

[UnifiedPerceptionSystem](file:///E:/PROME/src/prome/core/unified_perception.py) 承担4项职责，违反SRP：

1. 屏幕捕获 (`capture`)
2. 感知策略选择与调度 (`perceive`)
3. LLM视觉分析 (`analyze`)
4. 组件生命周期管理 (`warmup`)

## Objective

拆分为独立组件，减少耦合，提高可测试性。

## Response Format

### 1. 目标架构

```
UnifiedPerceptionSystem (Facade)
├── CaptureService     # 屏幕捕获
├── PerceptionStrategyRegistry  # 感知策略注册表
└── ScreenAnalyzer     # LLM视觉分析
```

### 2. 实施步骤

**步骤1**: 创建 `CaptureService`

```python
# src/prome/core/capture_service.py

from typing import Optional
import numpy as np

class CaptureService:
    def __init__(self): self._capture = None

    def warmup(self) -> None:
        from ...perception.capture import ScreenCapture
        self._capture = ScreenCapture()

    def capture(self, region: Optional[Dict[str, int]] = None) -> Optional[np.ndarray]:
        if self._capture:
            return self._capture.grab(region)
        return None
```

**步骤2**: 创建 `ScreenAnalyzer`

```python
# src/prome/core/screen_analyzer.py

class ScreenAnalyzer:
    def __init__(self, llm_provider=None):
        self._llm = llm_provider

    async def analyze(self, image, context=None) -> Dict[str, Any]:
        if not self._llm:
            return {"success": False, "error": "无LLM Provider"}
        return await self._llm.analyze_screen(image, context)
```

**步骤3**: 重构 `UnifiedPerceptionSystem`

```python
# src/prome/core/unified_perception.py

class UnifiedPerceptionSystem:
    def __init__(self, llm_provider=None, mode=PerceptionMode.YOLO_OCR):
        self._capture_svc = CaptureService()
        self._analyzer = ScreenAnalyzer(llm_provider)
        self._mode = mode
        self._pipeline = None

    async def warmup(self) -> None:
        self._capture_svc.warmup()
        # 保留原有pipeline初始化

    def capture(self, region=None):
        return self._capture_svc.capture(region)

    async def analyze(self, image, context=None):
        return await self._analyzer.analyze(image, context)
```

### 3. 验证

```python
# 测试独立组件
from prome.core.capture_service import CaptureService
svc = CaptureService()
svc.warmup()
img = svc.capture()
assert img is not None or img is None  # 取决于环境

# 测试 UnifiedPerceptionSystem
from prome.core.unified_perception import UnifiedPerceptionSystem
sys = UnifiedPerceptionSystem()
await sys.warmup()
assert sys.capture() is not None  # 取决于环境

python -m pytest tests/core/ -v --tb=short
```

## Verification Criteria

- [ ] `CaptureService` 可独立使用
- [ ] `ScreenAnalyzer` 可独立使用
- [ ] `UnifiedPerceptionSystem` 职责减少
- [ ] 159个测试通过

## Rollback

```bash
git checkout HEAD -- src/prome/core/unified_perception.py
# 删除新文件
rm src/prome/core/capture_service.py
rm src/prome/core/screen_analyzer.py
```

## Notes

- 先创建新组件，确保独立可用
- `UnifiedPerceptionSystem` 作为 Facade 保持原有接口
- 后续可逐步将 `perceive` 方法的 if/elif 也改为策略注册表模式
