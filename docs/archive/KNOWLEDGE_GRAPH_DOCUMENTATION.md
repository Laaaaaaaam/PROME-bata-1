# 知识图谱集成系统文档

## 系统概述

知识图谱集成系统是PROME项目的核心组件，提供基于Neo4j图数据库的因果链分析和技能依赖图管理功能。系统支持实体关系可视化、路径分析、影响评估、学习路径规划等高级功能。

## 核心功能模块

### 1. 因果链分析模块 (Causal Chain Analyzer)

#### 功能特性

- **实体管理**: 创建、查询、更新和删除因果实体
- **关系管理**: 建立实体间的因果关系，支持多种关系类型
- **路径分析**: 查找两个实体之间的所有因果路径
- **影响评估**: 评估实体的影响范围和强度
- **可视化展示**: 直观的图形化界面展示因果链

#### 实体类型

- `EVENT`: 事件 - 发生的具体事件
- `STATE`: 状态 - 系统或对象的状态
- `CONDITION`: 条件 - 影响事件发生的条件
- `RESULT`: 结果 - 事件或状态导致的结果

#### 关系类型

- `CAUSES`: 导致 - 直接因果关系
- `ENABLES`: 使能 - 使某事成为可能
- `PREVENTS`: 阻止 - 阻止某事发生

#### 使用示例

```python
from prome.memory.causal_chain import CausalChainAnalyzer
from prome.core.schemas import CausalEntity, CausalRelation
from uuid import uuid4

# 初始化分析器
analyzer = CausalChainAnalyzer()

# 创建因果实体
entity = CausalEntity(
    name="系统故障",
    entity_type="EVENT",
    description="系统出现故障事件"
)
entity_id = analyzer.create_entity(entity)

# 创建因果关系
relation = CausalRelation(
    source_entity_id=source_id,
    target_entity_id=target_id,
    relation_type="CAUSES",
    weight=0.9,
    description="系统故障导致服务中断"
)
relation_id = analyzer.create_relation(relation)

# 路径分析
paths = analyzer.find_causal_paths(start_id, end_id, max_depth=5)

# 影响评估
assessment = analyzer.assess_impact(entity_id, depth=3)
```

### 2. 技能依赖图模块 (Skill Dependency Graph)

#### 功能特性

- **技能节点管理**: 创建、查询、更新和删除技能节点
- **依赖关系管理**: 建立技能间的依赖关系
- **前置技能识别**: 自动识别学习某技能所需的前置技能
- **学习路径规划**: 规划从当前技能到目标技能的最优学习路径
- **技能缺口分析**: 分析当前技能与目标技能之间的差距

#### 技能属性

- `name`: 技能名称
- `category`: 技能类别
- `level`: 技能等级 (1-10)
- `difficulty`: 难度等级 (EASY, MEDIUM, HARD, EXPERT)
- `learning_time_hours`: 预计学习时间
- `prerequisites`: 前置技能列表

#### 依赖类型

- `REQUIRED`: 必需 - 必须掌握的前置技能
- `RECOMMENDED`: 推荐 - 建议掌握的前置技能
- `OPTIONAL`: 可选 - 可选的前置技能

#### 使用示例

```python
from prome.memory.skill_dependency import SkillDependencyGraph
from prome.core.schemas import SkillNode, SkillDependency

# 初始化技能图
skill_graph = SkillDependencyGraph()

# 创建技能节点
skill = SkillNode(
    name="深度学习",
    category="人工智能",
    level=7,
    difficulty="EXPERT",
    learning_time_hours=160,
    description="深度学习原理与应用"
)
skill_id = skill_graph.create_skill_node(skill)

# 创建依赖关系
dependency = SkillDependency(
    source_skill_id=prereq_id,
    target_skill_id=skill_id,
    dependency_type="REQUIRED",
    strength=1.0,
    description="机器学习是深度学习的前置技能"
)
dependency_id = skill_graph.create_dependency(dependency)

# 识别前置技能
prerequisites = skill_graph.identify_prerequisites("深度学习", recursive=True)

# 规划学习路径
path = skill_graph.plan_learning_path(
    current_skills=["Python基础", "数据结构"],
    target_skill="深度学习"
)

# 技能缺口分析
analysis = skill_graph.analyze_skill_gaps(
    current_skills=["Python基础"],
    target_skills=["深度学习", "自然语言处理"]
)
```

## API接口文档

### 因果链API

#### 创建因果实体
```
POST /api/causal/entities
Content-Type: application/json

{
  "name": "实体名称",
  "entity_type": "EVENT",
  "description": "实体描述",
  "properties": {}
}
```

#### 获取因果实体
```
GET /api/causal/entities/{entity_id}
```

#### 创建因果关系
```
POST /api/causal/relations
Content-Type: application/json

{
  "source_entity_id": "uuid",
  "target_entity_id": "uuid",
  "relation_type": "CAUSES",
  "weight": 0.9,
  "confidence": 1.0,
  "description": "关系描述"
}
```

#### 查找因果路径
```
POST /api/causal/paths
Content-Type: application/json

{
  "start_entity_id": "uuid",
  "end_entity_id": "uuid",
  "max_depth": 5
}
```

#### 影响评估
```
GET /api/causal/impact/{entity_id}?depth=3
```

#### 搜索实体
```
GET /api/causal/search?query=关键词&type=EVENT&limit=20
```

#### 获取统计信息
```
GET /api/causal/statistics
```

### 技能依赖图API

#### 创建技能节点
```
POST /api/skills/nodes
Content-Type: application/json

{
  "name": "技能名称",
  "category": "技能类别",
  "level": 5,
  "difficulty": "MEDIUM",
  "learning_time_hours": 80,
  "description": "技能描述"
}
```

#### 获取技能节点
```
GET /api/skills/nodes/{skill_id}
```

#### 创建技能依赖
```
POST /api/skills/dependencies
Content-Type: application/json

{
  "source_skill_id": "uuid",
  "target_skill_id": "uuid",
  "dependency_type": "REQUIRED",
  "strength": 1.0,
  "description": "依赖描述"
}
```

#### 识别前置技能
```
GET /api/skills/prerequisites/{skill_name}?recursive=true
```

#### 规划学习路径
```
POST /api/skills/learning-path
Content-Type: application/json

{
  "current_skills": ["技能1", "技能2"],
  "target_skill": "目标技能"
}
```

#### 技能缺口分析
```
POST /api/skills/gap-analysis
Content-Type: application/json

{
  "current_skills": ["技能1", "技能2"],
  "target_skills": ["目标技能1", "目标技能2"]
}
```

#### 获取技能层级
```
GET /api/skills/hierarchy?category=人工智能
```

#### 搜索技能
```
GET /api/skills/search?query=关键词&category=类别&difficulty=MEDIUM&limit=20
```

#### 获取统计信息
```
GET /api/skills/statistics
```

## 安装和配置

### 1. 安装依赖

```bash
pip install neo4j
```

### 2. 配置Neo4j

编辑 `.env` 文件：

```env
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here
```

### 3. 启动Neo4j

确保Neo4j数据库服务正在运行。可以使用Docker快速启动：

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

### 4. 运行测试

```bash
python scripts/test_knowledge_graph.py
```

### 5. 启动前端服务

```bash
python scripts/run_frontend.py
```

访问 `http://localhost:5000/knowledge-graph` 查看知识图谱可视化界面。

## 图形化界面使用指南

### 界面布局

- **左侧边栏**: 包含模式切换、统计信息、创建表单和分析工具
- **主视图区域**: D3.js力导向图可视化展示
- **控制按钮**: 缩放、重置视图、刷新图谱
- **图例**: 显示节点类型和颜色对应关系

### 操作流程

#### 因果链分析模式

1. **创建实体**
   - 输入实体名称
   - 选择实体类型
   - 填写描述
   - 点击"创建实体"

2. **创建关系**
   - 输入源实体和目标实体（支持搜索）
   - 选择关系类型
   - 设置权重（0-1）
   - 点击"创建关系"

3. **路径分析**
   - 输入起点和终点实体
   - 点击"查找路径"
   - 查看路径结果

4. **影响评估**
   - 输入实体名称
   - 点击"评估影响"
   - 查看影响范围和强度

#### 技能依赖图模式

1. **创建技能**
   - 输入技能名称和类别
   - 设置技能等级和难度
   - 填写描述和学习时间
   - 点击"创建技能"

2. **学习路径规划**
   - 输入当前技能（逗号分隔）
   - 输入目标技能
   - 点击"规划路径"
   - 查看学习序列和时间

3. **技能缺口分析**
   - 输入当前技能和目标技能列表
   - 点击"分析缺口"
   - 查看缺口分析结果

### 图谱交互

- **拖拽节点**: 按住节点拖动调整位置
- **缩放**: 使用鼠标滚轮或控制按钮
- **平移**: 按住空白区域拖动
- **查看详情**: 点击节点查看详细信息
- **悬停提示**: 鼠标悬停显示节点信息

## 性能优化

### 索引优化

系统自动创建以下索引以提升查询性能：

#### 因果链索引
- `causal_entity_id_index`: 实体ID索引
- `causal_entity_name_index`: 实体名称索引
- `causal_entity_type_index`: 实体类型索引
- `causal_relation_id_index`: 关系ID索引

#### 技能图索引
- `skill_node_id_index`: 技能ID索引
- `skill_node_name_index`: 技能名称索引
- `skill_node_category_index`: 技能类别索引
- `skill_node_level_index`: 技能等级索引
- `skill_dependency_id_index`: 依赖ID索引

### 查询优化建议

1. **限制路径深度**: 在路径分析时设置合理的 `max_depth`
2. **使用分页**: 在搜索时使用 `limit` 参数
3. **批量操作**: 尽量批量创建节点和关系
4. **定期维护**: 定期清理无用节点和关系

## 扩展开发

### 添加新的实体类型

在 `src/prome/core/schemas.py` 中扩展 `CausalEntity` 类：

```python
class CausalEntity(BaseModel):
    # ... 现有字段
    custom_field: Optional[str] = Field(None, description="自定义字段")
```

### 添加新的分析功能

在 `src/prome/memory/causal_chain.py` 中添加新方法：

```python
def custom_analysis(self, entity_id: UUID) -> Dict[str, Any]:
    """自定义分析功能"""
    # 实现分析逻辑
    pass
```

### 自定义可视化

修改 `frontend/static/knowledge_graph.js` 中的可视化逻辑：

```javascript
getNodeColor(node) {
    // 自定义节点颜色逻辑
    return customColorFunction(node);
}
```

## 故障排查

### Neo4j连接失败

**症状**: 系统提示"Neo4j未配置"或连接错误

**解决方案**:
1. 检查 `.env` 文件中的Neo4j配置
2. 确认Neo4j服务正在运行
3. 验证连接URI、用户名和密码

### 查询性能慢

**症状**: 图谱加载或查询响应缓慢

**解决方案**:
1. 确认索引已创建
2. 限制查询深度和结果数量
3. 检查Neo4j服务器资源使用情况

### 可视化显示异常

**症状**: 图谱不显示或显示不完整

**解决方案**:
1. 检查浏览器控制台错误
2. 确认数据已正确加载
3. 刷新页面重新加载

## 最佳实践

### 数据建模

1. **合理设计实体类型**: 根据业务需求选择合适的实体类型
2. **设置合理权重**: 关系权重应反映实际因果强度
3. **保持图谱简洁**: 避免创建过多冗余节点和关系

### 性能优化

1. **批量导入**: 大量数据时使用批量导入工具
2. **定期清理**: 删除无用的测试数据
3. **监控性能**: 定期检查查询性能和资源使用

### 安全考虑

1. **访问控制**: 在生产环境中配置Neo4j访问控制
2. **数据备份**: 定期备份图数据库
3. **输入验证**: 对用户输入进行验证和清理

## 相关资源

- [Neo4j官方文档](https://neo4j.com/docs/)
- [D3.js可视化库](https://d3js.org/)
- [Pydantic数据验证](https://pydantic-docs.helpmanual.io/)

## 联系支持

如有问题或建议，请通过以下方式联系：
- GitHub Issues
- 邮箱: 2667605815@qq.com
