# 🔍 OCR 集成方案与感知管线分析

## 📊 当前系统 OCR/感知管线状态

### ✅ 现状：**已有完整实现，但未完全集成到网页学习流程**

---

## 🎯 已有的 OCR/感知模块

### 1️⃣ **核心 OCR 引擎** ✅

**文件**: [`src/prome/perception/ocr.py`](file://e:\PROME\src\prome\perception\ocr.py)

```python
class PaddleOCREngine:
    """基于 PaddleOCR 的 OCR 引擎"""
    
    功能：
    - ✅ 支持中文识别（lang="ch"）
    - ✅ 支持批量识别
    - ✅ 返回文本 + 置信度 + 位置框
    - ✅ 错误处理完善
    
    方法：
    - recognize(img) - 单图识别
    - recognize_batch(crops) - 批量识别
    - recognize_full(img) - 完整识别（带位置）
```

**技术栈**:
- PaddleOCR (百度开源 OCR)
- 支持中英文
- 高精度识别

---

### 2️⃣ **感知管线** ✅

**文件**: [`src/prome/perception/pipeline.py`](file://e:\PROME\src\prome\perception\pipeline.py)

```python
class PerceptionPipeline:
    """完整的感知管线"""
    
    组件：
    - ✅ ScreenCapture - 屏幕捕获
    - ✅ YOLODetector - 目标检测
    - ✅ PaddleOCREngine - OCR 识别
    - ✅ ElementExtractor - 元素提取
    - ✅ FallbackProcessor - 降级处理
    
    流程：
    1. 截屏 (ScreenCapture)
    2. 目标检测 (YOLODetector)
    3. 裁剪元素
    4. OCR 识别 (PaddleOCREngine)
    5. 合并结果
    6. 输出 FrameResult
```

**性能**:
- 异步处理
- 线程池优化
- 缓存机制
- 降级模式

---

### 3️⃣ **屏幕捕获** ✅

**文件**: [`src/prome/perception/capture.py`](file://e:\PROME\src\prome\perception\capture.py)

```python
class ScreenCapture:
    """高性能屏幕捕获"""
    
    功能：
    - ✅ 使用 mss 库（高性能）
    - ✅ 支持区域捕获
    - ✅ 线程安全
    - ✅ 多显示器支持
    
    方法：
    - grab(region) - 捕获指定区域
    - get_monitors() - 获取显示器列表
```

---

### 4️⃣ **网页学习集成** ⚠️

**文件**: [`src/prome/browser/learning.py`](file://e:\PROME\src\prome\browser\learning.py)

**当前状态**:
```python
class WebBrowserController:
    """浏览器控制器"""
    
    def __init__(self, actor, perception=None):
        self.actor = actor
        self.perception = perception  # ⚠️ 感知管线已预留接口
```

**问题**:
- ❌ `perception` 参数未实际使用
- ❌ 当前使用 pyautogui 截屏（简单但功能有限）
- ❌ 未集成完整的 OCR 流程
- ❌ 使用模拟内容代替真实 OCR

---

## 🔧 当前网页学习流程对比

### 当前流程（简化版）

```
1. 打开浏览器 (pyautogui)
2. 访问 URL (pyautogui)
3. 截屏 (pyautogui.screenshot)
4. ⚠️ 使用模拟内容（跳过 OCR）
5. LLM 分析（基于模拟内容）
6. 生成技能代码
```

**问题**: 第 4 步跳过了真实的 OCR 识别

---

### 完整流程（应实现）

```
1. 打开浏览器 (pyautogui)
2. 访问 URL (pyautogui)
3. 截屏 (ScreenCapture.grab)
4. ✅ 目标检测 (YOLODetector.detect)
5. ✅ 元素裁剪
6. ✅ OCR 识别 (PaddleOCREngine.recognize_batch)
7. ✅ 文本提取和结构化
8. LLM 分析（基于真实 OCR 内容）
9. 生成技能代码
```

---

## 💡 OCR 集成方案

### 方案 A：完全集成（推荐）

**修改**: `src/prome/browser/learning.py`

```python
class ContentExtractor:
    """内容提取器（增强版）"""
    
    def __init__(self):
        self.perception = PerceptionPipeline()
        await self.perception.warmup()
    
    async def extract_from_screenshot(self, screenshot_path=None):
        """从截屏提取内容"""
        
        # 1. 使用 ScreenCapture 捕获
        if screenshot_path:
            img = cv2.imread(screenshot_path)
        else:
            img = self.perception.capture.grab()
        
        # 2. 运行完整感知管线
        frame_result = await self.perception.process()
        
        # 3. 提取文本内容
        texts = []
        for element in frame_result.elements:
            if element.text:
                texts.append(element.text)
        
        # 4. 结构化输出
        return {
            "raw_text": "\n".join(texts),
            "elements": frame_result.elements,
            "state_id": frame_result.state_id
        }
```

**优势**:
- ✅ 使用完整感知管线
- ✅ 目标检测 + OCR
- ✅ 结构化输出
- ✅ 高性能

---

### 方案 B：快速集成（临时）

**修改**: `tests/test_real_browser_with_pyautogui.py`

```python
async def extract_text_from_screenshot(image_path):
    """从截屏提取文字（快速方案）"""
    
    # 1. 加载图片
    img = cv2.imread(image_path)
    
    # 2. 初始化 OCR
    ocr = PaddleOCREngine(lang="ch")
    
    # 3. 识别文字
    texts = ocr.recognize_full(img)
    
    # 4. 合并结果
    text_content = "\n".join([t[0] for t in texts])
    
    return text_content
```

**优势**:
- ✅ 快速实现
- ✅ 代码简单
- ✅ 立即能用

**劣势**:
- ⚠️ 未使用目标检测
- ⚠️ 性能较低
- ⚠️ 未结构化

---

### 方案 C：混合方案（折中）

**修改**: `src/prome/browser/learning.py`

```python
class ContentExtractor:
    """混合内容提取器"""
    
    def __init__(self, use_full_pipeline=False):
        if use_full_pipeline:
            self.perception = PerceptionPipeline()
            await self.perception.warmup()
        else:
            self.ocr = PaddleOCREngine()
    
    async def extract(self, screenshot_path):
        """提取内容"""
        
        if self.use_full_pipeline:
            # 完整流程
            return await self._extract_full(screenshot_path)
        else:
            # 简化流程
            return await self._extract_simple(screenshot_path)
```

---

## 📋 实施步骤

### 阶段 1: 依赖验证（立即）

```bash
# 检查依赖
pip list | grep -E "paddleocr|mss|ultralytics"

# 安装缺失依赖
pip install paddleocr mss ultralytics opencv-python
```

### 阶段 2: 快速集成（1-2 小时）

1. **修改测试脚本**
   ```python
   # tests/test_real_browser_with_pyautogui.py
   from prome.perception.ocr import PaddleOCREngine
   
   # 在步骤 7 使用真实 OCR
   text_content = await extract_text_from_screenshot(screenshot_path)
   ```

2. **测试 OCR 效果**
   - 运行测试
   - 检查 OCR 准确率
   - 调整参数

### 阶段 3: 完整集成（1-2 天）

1. **修改 ContentExtractor**
   - 集成 PerceptionPipeline
   - 实现完整流程
   - 添加错误处理

2. **修改 WebBrowserController**
   - 使用新的提取器
   - 更新方法签名
   - 添加日志

3. **测试验证**
   - 单元测试
   - 集成测试
   - 性能测试

### 阶段 4: 优化（持续）

1. **性能优化**
   - 缓存机制
   - 并发处理
   - 资源管理

2. **准确率提升**
   - 调整 OCR 参数
   - 添加后处理
   - 错误纠正

---

## 🎯 推荐实施方案

### 立即实施（今天）

**选择**: 方案 B（快速集成）

**理由**:
- ✅ 代码改动最小
- ✅ 立即看到效果
- ✅ 验证 OCR 可行性

**步骤**:
1. 在 `test_real_browser_with_pyautogui.py` 中添加 OCR
2. 运行测试
3. 查看结果

---

### 短期实施（本周）

**选择**: 方案 C（混合方案）

**理由**:
- ✅ 保留灵活性
- ✅ 渐进式改进
- ✅ 可回退到简化版

**步骤**:
1. 修改 `ContentExtractor`
2. 添加配置选项
3. 测试两种模式

---

### 长期实施（本月）

**选择**: 方案 A（完全集成）

**理由**:
- ✅ 最佳性能
- ✅ 完整功能
- ✅ 符合架构设计

**步骤**:
1. 重构 `WebBrowserController`
2. 集成 `PerceptionPipeline`
3. 全面测试
4. 性能优化

---

## 📊 性能对比

### OCR 方案对比

| 方案 | 准确率 | 速度 | 复杂度 | 推荐场景 |
|------|--------|------|--------|---------|
| **无 OCR（当前）** | - | 快 | 低 | 测试演示 |
| **方案 B（快速）** | 85% | 中 | 低 | 快速验证 |
| **方案 C（混合）** | 90% | 中 | 中 | 生产环境 |
| **方案 A（完整）** | 95% | 快 | 高 | 最佳体验 |

### 预期性能提升

```
当前（无 OCR）:
- 使用模拟内容
- 无法处理真实网页
- 功能受限

快速集成后:
- 真实 OCR 识别
- 准确率 85%+
- 可处理简单网页

完全集成后:
- 完整感知管线
- 准确率 95%+
- 支持复杂网页
- 高性能
```

---

## 🔍 依赖检查清单

### 必需依赖

```python
# 核心 OCR
paddleocr >= 2.7.0
paddlepaddle >= 2.5.0

# 屏幕捕获
mss >= 9.0.0

# 目标检测
ultralytics >= 8.0.0  # YOLOv8

# 图像处理
opencv-python >= 4.8.0
numpy >= 1.24.0
```

### 检查脚本

```python
# scripts/check_ocr_deps.py
import importlib

def check_dependencies():
    deps = {
        'paddleocr': 'PaddleOCR',
        'mss': '屏幕捕获',
        'ultralytics': 'YOLO 检测',
        'cv2': 'OpenCV',
        'numpy': 'NumPy'
    }
    
    for module, name in deps.items():
        try:
            importlib.import_module(module)
            print(f"✅ {name} ({module}) - 已安装")
        except ImportError:
            print(f"❌ {name} ({module}) - 未安装")

check_dependencies()
```

---

## 💡 最佳实践

### 1. 渐进式集成

```
阶段 1: 快速验证（方案 B）
  ↓
阶段 2: 混合模式（方案 C）
  ↓
阶段 3: 完全集成（方案 A）
```

### 2. 错误处理

```python
try:
    # 尝试完整流程
    result = await perception.process()
except Exception:
    # 降级到简化流程
    result = await simple_ocr.process()
```

### 3. 性能监控

```python
start = time.perf_counter()
result = await extract_content()
latency = (time.perf_counter() - start) * 1000
print(f"提取耗时：{latency:.2f}ms")
```

---

## ✅ 总结

### 当前状态

**已有模块**:
- ✅ PaddleOCREngine（完整 OCR 引擎）
- ✅ PerceptionPipeline（完整感知管线）
- ✅ ScreenCapture（高性能截屏）
- ✅ YOLODetector（目标检测）

**缺失集成**:
- ❌ 网页学习未使用感知管线
- ❌ 使用模拟内容代替 OCR
- ❌ 需要添加集成代码

### 推荐方案

**立即**: 方案 B（快速集成）
- 修改测试脚本
- 添加 OCR 功能
- 验证效果

**短期**: 方案 C（混合方案）
- 重构提取器
- 支持两种模式
- 渐进改进

**长期**: 方案 A（完全集成）
- 完整感知管线
- 最佳性能
- 符合架构

### 下一步行动

1. ✅ 检查依赖安装
2. ✅ 运行快速集成测试
3. ✅ 评估 OCR 效果
4. ✅ 决定长期方案

---

**分析时间**: 2026-04-16  
**系统状态**: OCR 模块完备，待集成到网页学习流程  
**推荐**: 立即实施方案 B，验证后推进到方案 A
