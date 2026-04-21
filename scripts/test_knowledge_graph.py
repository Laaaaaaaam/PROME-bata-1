#!/usr/bin/env python3
"""
知识图谱集成系统测试脚本
测试因果链分析和技能依赖图功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from prome.memory.causal_chain import CausalChainAnalyzer
from prome.memory.skill_dependency import SkillDependencyGraph
from prome.core.schemas import CausalEntity, CausalRelation, SkillNode, SkillDependency
from uuid import uuid4
import time


def test_causal_chain():
    """测试因果链分析功能"""
    print("=" * 60)
    print("测试因果链分析模块")
    print("=" * 60)
    
    analyzer = CausalChainAnalyzer()
    
    if not analyzer.enabled:
        print("⚠️  Neo4j未配置，跳过因果链测试")
        print("请在.env文件中配置Neo4j连接信息")
        return
    
    print("\n1. 创建索引...")
    if analyzer.create_indexes():
        print("✓ 索引创建成功")
    
    print("\n2. 创建因果实体...")
    entities_data = [
        {"name": "系统故障", "entity_type": "EVENT", "description": "系统出现故障事件"},
        {"name": "服务中断", "entity_type": "RESULT", "description": "服务停止运行"},
        {"name": "用户投诉", "entity_type": "EVENT", "description": "用户提交投诉"},
        {"name": "高负载", "entity_type": "CONDITION", "description": "系统负载过高"},
        {"name": "资源不足", "entity_type": "STATE", "description": "系统资源不足"},
        {"name": "性能下降", "entity_type": "RESULT", "description": "系统性能降低"},
    ]
    
    entity_ids = []
    for data in entities_data:
        entity = CausalEntity(**data)
        entity_id = analyzer.create_entity(entity)
        if entity_id:
            entity_ids.append(entity_id)
            print(f"✓ 创建实体: {data['name']} (ID: {entity_id})")
    
    print(f"\n共创建 {len(entity_ids)} 个实体")
    
    print("\n3. 创建因果关系...")
    if len(entity_ids) >= 6:
        relations_data = [
            {"source_idx": 0, "target_idx": 1, "relation_type": "CAUSES", "weight": 0.9, "description": "系统故障导致服务中断"},
            {"source_idx": 1, "target_idx": 2, "relation_type": "CAUSES", "weight": 0.8, "description": "服务中断导致用户投诉"},
            {"source_idx": 3, "target_idx": 4, "relation_type": "CAUSES", "weight": 0.7, "description": "高负载导致资源不足"},
            {"source_idx": 4, "target_idx": 5, "relation_type": "CAUSES", "weight": 0.8, "description": "资源不足导致性能下降"},
            {"source_idx": 3, "target_idx": 0, "relation_type": "ENABLES", "weight": 0.6, "description": "高负载使能系统故障"},
        ]
        
        relation_ids = []
        for rel_data in relations_data:
            relation = CausalRelation(
                source_entity_id=entity_ids[rel_data["source_idx"]],
                target_entity_id=entity_ids[rel_data["target_idx"]],
                relation_type=rel_data["relation_type"],
                weight=rel_data["weight"],
                description=rel_data["description"]
            )
            relation_id = analyzer.create_relation(relation)
            if relation_id:
                relation_ids.append(relation_id)
                print(f"✓ 创建关系: {rel_data['description']}")
        
        print(f"\n共创建 {len(relation_ids)} 个关系")
    
    print("\n4. 测试路径分析...")
    if len(entity_ids) >= 2:
        paths = analyzer.find_causal_paths(entity_ids[3], entity_ids[2], max_depth=5)
        print(f"从'高负载'到'用户投诉'的路径数量: {len(paths)}")
        for i, path in enumerate(paths, 1):
            print(f"  路径{i}: 长度={path.path_length}, 权重={path.total_weight:.2f}")
    
    print("\n5. 测试影响评估...")
    if len(entity_ids) >= 1:
        assessment = analyzer.assess_impact(entity_ids[3], depth=3)
        if assessment:
            print(f"'高负载'的影响评估:")
            print(f"  直接影响: {len(assessment.direct_impacts)} 个实体")
            print(f"  间接影响: {len(assessment.indirect_impacts)} 个实体")
            print(f"  总影响评分: {assessment.total_impact_score:.2f}")
    
    print("\n6. 测试搜索功能...")
    search_results = analyzer.search_entities("故障")
    print(f"搜索'故障'的结果: {len(search_results)} 个实体")
    for result in search_results:
        print(f"  - {result['name']} ({result['entity_type']})")
    
    print("\n7. 获取统计信息...")
    stats = analyzer.get_statistics()
    print(f"实体总数: {stats.get('entity_count', 0)}")
    print(f"关系总数: {stats.get('relation_count', 0)}")
    
    analyzer.close()
    print("\n✓ 因果链分析测试完成")


def test_skill_dependency():
    """测试技能依赖图功能"""
    print("\n" + "=" * 60)
    print("测试技能依赖图模块")
    print("=" * 60)
    
    graph = SkillDependencyGraph()
    
    if not graph.enabled:
        print("⚠️  Neo4j未配置，跳过技能依赖图测试")
        print("请在.env文件中配置Neo4j连接信息")
        return
    
    print("\n1. 创建索引...")
    if graph.create_indexes():
        print("✓ 索引创建成功")
    
    print("\n2. 创建技能节点...")
    skills_data = [
        {"name": "Python基础", "category": "编程语言", "level": 1, "difficulty": "EASY", "learning_time_hours": 40, "description": "Python编程基础"},
        {"name": "数据结构", "category": "计算机科学", "level": 2, "difficulty": "MEDIUM", "learning_time_hours": 60, "description": "基础数据结构"},
        {"name": "算法设计", "category": "计算机科学", "level": 3, "difficulty": "HARD", "learning_time_hours": 80, "description": "算法设计与分析"},
        {"name": "机器学习", "category": "人工智能", "level": 5, "difficulty": "HARD", "learning_time_hours": 120, "description": "机器学习基础"},
        {"name": "深度学习", "category": "人工智能", "level": 7, "difficulty": "EXPERT", "learning_time_hours": 160, "description": "深度学习原理与应用"},
        {"name": "自然语言处理", "category": "人工智能", "level": 8, "difficulty": "EXPERT", "learning_time_hours": 100, "description": "NLP技术"},
    ]
    
    skill_ids = []
    for data in skills_data:
        skill = SkillNode(**data)
        skill_id = graph.create_skill_node(skill)
        if skill_id:
            skill_ids.append(skill_id)
            print(f"✓ 创建技能: {data['name']} (等级: {data['level']})")
    
    print(f"\n共创建 {len(skill_ids)} 个技能节点")
    
    print("\n3. 创建技能依赖关系...")
    if len(skill_ids) >= 6:
        dependencies_data = [
            {"source_idx": 0, "target_idx": 1, "dependency_type": "REQUIRED", "strength": 1.0, "description": "Python基础是数据结构的前置技能"},
            {"source_idx": 1, "target_idx": 2, "dependency_type": "REQUIRED", "strength": 1.0, "description": "数据结构是算法设计的前置技能"},
            {"source_idx": 0, "target_idx": 3, "dependency_type": "REQUIRED", "strength": 0.9, "description": "Python基础是机器学习的前置技能"},
            {"source_idx": 2, "target_idx": 3, "dependency_type": "RECOMMENDED", "strength": 0.7, "description": "算法设计推荐作为机器学习前置"},
            {"source_idx": 3, "target_idx": 4, "dependency_type": "REQUIRED", "strength": 1.0, "description": "机器学习是深度学习的前置技能"},
            {"source_idx": 4, "target_idx": 5, "dependency_type": "REQUIRED", "strength": 0.9, "description": "深度学习是NLP的前置技能"},
        ]
        
        dependency_ids = []
        for dep_data in dependencies_data:
            dependency = SkillDependency(
                source_skill_id=skill_ids[dep_data["source_idx"]],
                target_skill_id=skill_ids[dep_data["target_idx"]],
                dependency_type=dep_data["dependency_type"],
                strength=dep_data["strength"],
                description=dep_data["description"]
            )
            dependency_id = graph.create_dependency(dependency)
            if dependency_id:
                dependency_ids.append(dependency_id)
                print(f"✓ 创建依赖: {dep_data['description']}")
        
        print(f"\n共创建 {len(dependency_ids)} 个依赖关系")
    
    print("\n4. 测试前置技能识别...")
    if len(skill_ids) >= 5:
        prerequisites = graph.identify_prerequisites("深度学习", recursive=True)
        print(f"'深度学习'的前置技能:")
        for prereq in prerequisites:
            print(f"  - {prereq['name']} (等级: {prereq['level']}, 难度: {prereq['difficulty']})")
    
    print("\n5. 测试学习路径规划...")
    if len(skill_ids) >= 5:
        current_skills = ["Python基础"]
        target_skill = "深度学习"
        path = graph.plan_learning_path(current_skills, target_skill)
        
        if path:
            print(f"从当前技能到'{target_skill}'的学习路径:")
            print(f"  学习序列: {' → '.join(path.skill_sequence)}")
            print(f"  预计时间: {path.total_time_hours:.1f} 小时")
            print(f"  难度等级: {path.difficulty_level}")
            print(f"  技能缺口: {', '.join(path.skill_gaps)}")
    
    print("\n6. 测试技能缺口分析...")
    if len(skill_ids) >= 5:
        current_skills = ["Python基础", "数据结构"]
        target_skills = ["深度学习", "自然语言处理"]
        analysis = graph.analyze_skill_gaps(current_skills, target_skills)
        
        print(f"技能缺口分析结果:")
        print(f"  总缺口数: {analysis['total_gaps']}")
        print(f"  缺口技能: {', '.join(analysis['skill_gaps'])}")
        print(f"  预计总学习时间: {analysis['estimated_total_time']:.1f} 小时")
    
    print("\n7. 测试技能层级结构...")
    hierarchy = graph.get_skill_hierarchy()
    print(f"技能层级结构:")
    for category, skills in hierarchy.items():
        print(f"  {category}:")
        for skill in skills[:3]:
            print(f"    - {skill['name']} (等级: {skill['level']})")
    
    print("\n8. 测试搜索功能...")
    search_results = graph.search_skills("学习", difficulty="HARD")
    print(f"搜索难度为'HARD'且包含'学习'的技能: {len(search_results)} 个")
    for result in search_results:
        print(f"  - {result['name']} ({result['category']})")
    
    print("\n9. 获取统计信息...")
    stats = graph.get_statistics()
    print(f"技能总数: {stats.get('skill_count', 0)}")
    print(f"依赖关系总数: {stats.get('dependency_count', 0)}")
    
    graph.close()
    print("\n✓ 技能依赖图测试完成")


def main():
    """主测试函数"""
    print("\n" + "╔" + "═" * 58 + "╗")
    print("║" + " " * 10 + "知识图谱集成系统 - 功能测试" + " " * 18 + "║")
    print("╚" + "═" * 58 + "╝")
    
    start_time = time.time()
    
    try:
        test_causal_chain()
        test_skill_dependency()
        
        elapsed_time = time.time() - start_time
        print("\n" + "=" * 60)
        print(f"✓ 所有测试完成 (耗时: {elapsed_time:.2f}秒)")
        print("=" * 60)
        
        print("\n📝 使用说明:")
        print("1. 启动前端服务: python scripts/run_frontend.py")
        print("2. 访问知识图谱页面: http://localhost:5000/knowledge-graph")
        print("3. 在界面中可以进行:")
        print("   - 创建因果实体和关系")
        print("   - 创建技能节点和依赖关系")
        print("   - 查看图谱可视化")
        print("   - 进行路径分析和影响评估")
        print("   - 规划学习路径和分析技能缺口")
        
    except Exception as e:
        print(f"\n❌ 测试过程中出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
