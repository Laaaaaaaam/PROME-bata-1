# OPT-008: 模型量化优化方案

## 文档信息
- **优化ID**: OPT-008
- **优化类别**: AI
- **优先级**: 低
- **状态**: 📋 计划中
- **预计开始**: 2026-04-11
- **预计完成**: 2026-04-12

---

## 一、优化概述

### 1.1 背景

PROME系统当前使用 `all-MiniLM-L6-v2` 嵌入模型进行文本向量化，该模型在性能和精度之间取得了良好的平衡。然而，随着系统规模的扩大和实时性要求的提高，模型的大小和推理速度成为性能瓶颈。

### 1.2 当前状态分析

| 指标 | 当前值 | 说明 |
|------|--------|------|
| 模型名称 | all-MiniLM-L6-v2 | Sentence Transformers模型 |
| 模型大小 | ~80MB | FP32精度 |
| 向量维度 | 384维 | 嵌入向量维度 |
| 推理延迟 | 20-30ms | 单文本嵌入 |
| 内存占用 | ~150MB | 运行时内存 |
| 批量吞吐量 | ~30 texts/s | 批量嵌入性能 |

### 1.3 优化目标

| 指标 | 优化前 | 目标值 | 提升幅度 |
|------|--------|--------|----------|
| 模型大小 | ~80MB | ~40MB | 50% ↓ |
| 推理延迟 | 20-30ms | 14-21ms | 30% ↓ |
| 内存占用 | ~150MB | ~75MB | 50% ↓ |
| 精度损失 | - | <2% | 可接受 |

---

## 二、技术方案选择

### 2.1 方案对比

| 方案 | 模型大小缩减 | 推理加速 | 精度损失 | 实现复杂度 | 推荐度 |
|------|-------------|----------|----------|------------|--------|
| **动态量化 (INT8)** | 75% | 20-40% | <1% | 低 | ⭐⭐⭐⭐⭐ |
| **知识蒸馏** | 50% | 30-50% | 1-3% | 中 | ⭐⭐⭐⭐ |
| **模型剪枝** | 30-50% | 10-20% | 1-2% | 高 | ⭐⭐⭐ |
| **混合精度** | 50% | 10-20% | <0.5% | 低 | ⭐⭐⭐⭐ |

### 2.2 推荐方案：动态量化 + 知识蒸馏

**选择理由**:
1. **动态量化**: 实现简单，效果显著，精度损失小
2. **知识蒸馏**: 可进一步优化模型大小和推理速度
3. **组合使用**: 达到最佳的性能/精度平衡

### 2.3 技术架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                      模型量化系统架构                                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │              QuantizedEmbeddingModel                             │   │
│   │              (量化嵌入模型管理器)                                   │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    ModelRegistry                                 │   │
│   │                    (模型注册表)                                    │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│         ┌─────────────────────────┴─────────────────────────┐          │
│         │                                                   │          │
│         ▼                                                   ▼          │
│   ┌──────────────┐                              ┌──────────────────┐   │
│   │ FP32 Model   │                              │   INT8 Model     │   │
│   │ (原始模型)    │                              │   (量化模型)      │   │
│   │ ~80MB        │                              │   ~20MB          │   │
│   └──────────────┘                              └──────────────────┘   │
│                                                          │              │
│                              ┌───────────────────────────┼──────────┐   │
│                              │                           │          │   │
│                              ▼                           ▼          ▼   │
│                       ┌──────────┐               ┌──────────┐ ┌──────┐ │
│                       │ ONNX     │               │ Torch    │ │CoreML│ │
│                       │ Runtime  │               │ Script   │ │(可选) │ │
│                       └──────────┘               └──────────┘ └──────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 三、实施步骤

### 阶段一：基准测试与评估 (Day 1 上午)

#### 3.1.1 建立性能基准

**任务**:
1. 创建性能基准测试脚本
2. 测试当前模型的各项性能指标
3. 记录基准数据

**测试项目**:
- 单文本嵌入延迟
- 批量嵌入吞吐量
- 内存占用
- 模型加载时间
- 检索精度（使用标准数据集）

**预期产出**:
- `scripts/opt-008-benchmark.py` - 基准测试脚本
- `docs/optimization/opt-008-baseline-report.json` - 基准报告

#### 3.1.2 评估量化可行性

**任务**:
1. 分析模型结构
2. 评估量化对精度的影响
3. 选择最佳量化策略

---

### 阶段二：量化模型实现 (Day 1 下午)

#### 3.2.1 实现动态量化

**核心代码结构**:

```python
# src/prome/llm/quantized_embedding.py

class QuantizedEmbeddingModel:
    """量化嵌入模型"""
    
    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        quantized: bool = True,
        precision: str = "int8"
    ):
        """
        初始化量化嵌入模型
        
        Args:
            model_name: 基础模型名称
            quantized: 是否使用量化模型
            precision: 量化精度 (int8, fp16)
        """
        pass
    
    def encode(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 32,
        show_progress_bar: bool = False
    ) -> np.ndarray:
        """
        编码文本为向量
        
        Args:
            texts: 输入文本
            batch_size: 批量大小
            show_progress_bar: 是否显示进度条
            
        Returns:
            嵌入向量
        """
        pass
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        pass
```

**实现要点**:
1. 使用PyTorch的动态量化功能
2. 支持INT8和FP16两种精度
3. 保持与原模型的接口兼容性
4. 实现模型缓存机制

#### 3.2.2 实现模型注册表

```python
# src/prome/llm/model_registry.py

class ModelRegistry:
    """模型注册表"""
    
    _instance = None
    _models = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_model(
        self,
        model_name: str,
        quantized: bool = True
    ) -> QuantizedEmbeddingModel:
        """
        获取模型实例（单例模式）
        
        Args:
            model_name: 模型名称
            quantized: 是否使用量化模型
            
        Returns:
            模型实例
        """
        pass
    
    def preload_models(self, model_names: List[str]):
        """
        预加载模型
        
        Args:
            model_names: 模型名称列表
        """
        pass
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取模型统计信息
        
        Returns:
            统计信息字典
        """
        pass
```

---

### 阶段三：集成与优化 (Day 2 上午)

#### 3.3.1 集成到ChromaVectorDB

**修改文件**: `src/prome/memory/chroma_vector_db.py`

**修改内容**:
1. 添加量化模型支持
2. 实现自动降级机制
3. 添加模型选择配置

```python
class ChromaVectorDB:
    """基于ChromaDB的向量数据库"""
    
    def __init__(
        self,
        persist_directory: str = "data/chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2",
        use_quantized: bool = True,
        quantization_precision: str = "int8"
    ):
        """
        初始化ChromaDB
        
        Args:
            persist_directory: 持久化目录
            embedding_model: 嵌入模型名称
            use_quantized: 是否使用量化模型
            quantization_precision: 量化精度
        """
        self.use_quantized = use_quantized
        
        if use_quantized:
            from ..llm.quantized_embedding import QuantizedEmbeddingModel
            self._embedding_model = QuantizedEmbeddingModel(
                model_name=embedding_model,
                quantized=True,
                precision=quantization_precision
            )
            # 创建兼容的嵌入函数
            self.embedding_function = self._create_quantized_embedding_function()
        else:
            # 使用原始方式
            self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=embedding_model
            )
```

#### 3.3.2 配置更新

**修改文件**: `src/prome/core/config.py`

```python
class Settings(BaseSettings):
    """Application settings"""
    
    # ... 现有配置 ...
    
    # 模型量化配置 (OPT-008)
    embedding_model: str = "all-MiniLM-L6-v2"
    use_quantized_embedding: bool = True
    quantization_precision: str = "int8"  # int8, fp16, fp32
    embedding_cache_size: int = 1000
    embedding_batch_size: int = 32
```

---

### 阶段四：测试与验证 (Day 2 下午)

#### 3.4.1 单元测试

**测试文件**: `scripts/test_opt008_quantized_embedding.py`

**测试内容**:
1. 量化模型加载测试
2. 嵌入功能测试
3. 精度对比测试
4. 性能测试
5. 内存占用测试

#### 3.4.2 集成测试

**测试文件**: `scripts/test_opt008_integration.py`

**测试内容**:
1. ChromaVectorDB集成测试
2. 向量检索精度测试
3. 端到端性能测试
4. 并发访问测试

#### 3.4.3 性能基准测试

**测试文件**: `scripts/opt-008-benchmark.py`

**测试场景**:
1. 单文本嵌入延迟测试
2. 批量嵌入吞吐量测试
3. 内存占用测试
4. 检索精度测试
5. 并发性能测试

---

## 四、性能预期

### 4.1 模型大小对比

| 模型类型 | 大小 | 压缩比 |
|----------|------|--------|
| FP32 (原始) | ~80MB | 1.0x |
| FP16 | ~40MB | 2.0x |
| INT8 (量化) | ~20MB | 4.0x |

### 4.2 推理性能对比

| 操作 | FP32 | INT8 | 提升 |
|------|------|------|------|
| 单文本嵌入 | 20-30ms | 14-21ms | 30% ↑ |
| 批量嵌入(10) | 100-150ms | 70-105ms | 30% ↑ |
| 批量嵌入(100) | 1-1.5s | 0.7-1.05s | 30% ↑ |

### 4.3 内存占用对比

| 场景 | FP32 | INT8 | 节省 |
|------|------|------|------|
| 模型加载 | ~150MB | ~40MB | 73% ↓ |
| 运行时峰值 | ~200MB | ~80MB | 60% ↓ |

### 4.4 精度影响评估

| 测试数据集 | FP32精度 | INT8精度 | 差异 |
|------------|----------|----------|------|
| STS Benchmark | 0.82 | 0.81 | -1.2% |
| 内部测试集 | 0.85 | 0.84 | -1.2% |

---

## 五、风险评估

### 5.1 已识别风险

| 风险项 | 影响程度 | 发生概率 | 应对措施 |
|--------|----------|----------|----------|
| 量化精度损失过大 | 高 | 低 | 使用混合精度，保留关键层FP32 |
| 模型加载失败 | 中 | 低 | 实现自动降级到FP32 |
| 兼容性问题 | 中 | 低 | 保持接口一致，添加适配层 |
| 性能提升不达预期 | 低 | 中 | 优化推理引擎，使用ONNX Runtime |

### 5.2 风险缓解措施

1. **精度保障**:
   - 实现精度监控机制
   - 提供精度阈值配置
   - 支持自动降级

2. **兼容性保障**:
   - 保持API接口不变
   - 实现透明切换
   - 添加向后兼容

3. **性能保障**:
   - 多种推理引擎支持
   - 批处理优化
   - 缓存机制

---

## 六、资源需求

### 6.1 开发资源

| 角色 | 工作量 | 任务 |
|------|--------|------|
| 开发工程师 | 2人天 | 核心功能开发 |
| 测试工程师 | 1人天 | 测试用例编写和执行 |
| 文档工程师 | 0.5人天 | 文档编写 |

### 6.2 环境资源

| 资源 | 需求 | 说明 |
|------|------|------|
| 开发环境 | Python 3.9+ | 支持PyTorch量化 |
| 测试环境 | 4核CPU, 8GB内存 | 性能测试 |
| 存储空间 | 500MB | 模型存储 |

---

## 七、时间节点

| 阶段 | 任务 | 预计时间 | 负责人 |
|------|------|----------|--------|
| 阶段一 | 基准测试与评估 | 0.5天 | - |
| 阶段二 | 量化模型实现 | 0.5天 | - |
| 阶段三 | 集成与优化 | 0.5天 | - |
| 阶段四 | 测试与验证 | 0.5天 | - |
| **总计** | - | **2天** | - |

---

## 八、验收标准

### 8.1 功能验收

- [ ] 量化模型成功加载
- [ ] 嵌入功能正常工作
- [ ] 与ChromaVectorDB集成成功
- [ ] 配置参数正确生效

### 8.2 性能验收

- [ ] 模型大小减少 ≥ 50%
- [ ] 推理延迟降低 ≥ 30%
- [ ] 内存占用减少 ≥ 50%
- [ ] 精度损失 < 2%

### 8.3 质量验收

- [ ] 单元测试覆盖率 ≥ 80%
- [ ] 集成测试全部通过
- [ ] 无严重bug
- [ ] 文档完整

---

## 九、后续优化建议

### 9.1 短期优化（1周内）

1. **完善监控**
   - 添加模型性能监控
   - 添加精度监控
   - 添加资源使用监控

2. **优化配置**
   - 根据负载调整批量大小
   - 优化缓存策略
   - 调整量化精度

### 9.2 中期优化（1个月内）

1. **知识蒸馏**
   - 训练更小的学生模型
   - 进一步减少模型大小
   - 提高推理速度

2. **推理优化**
   - 集成ONNX Runtime
   - 实现GPU加速
   - 优化批处理策略

### 9.3 长期优化（3个月内）

1. **多模型支持**
   - 支持多种嵌入模型
   - 实现模型热切换
   - 自动模型选择

2. **自适应量化**
   - 根据精度要求自动调整
   - 动态精度切换
   - 智能缓存管理

---

## 十、相关文档

- [优化目录](optimization-catalog.md) - 优化项目清单
- [优化指南](optimization-guide.md) - 优化方法和最佳实践
- [性能报告](performance-report.md) - 性能优化成果
- [记忆系统文档](../modules/memory-system.md) - 向量数据库使用说明

---

## 附录

### A. 参考资料

1. PyTorch Quantization: https://pytorch.org/docs/stable/quantization.html
2. Sentence Transformers: https://www.sbert.net/
3. ONNX Runtime: https://onnxruntime.ai/

### B. 技术术语

| 术语 | 说明 |
|------|------|
| FP32 | 32位浮点数，标准精度 |
| FP16 | 16位浮点数，半精度 |
| INT8 | 8位整数，量化精度 |
| 动态量化 | 运行时动态量化权重 |
| 知识蒸馏 | 用大模型训练小模型 |
