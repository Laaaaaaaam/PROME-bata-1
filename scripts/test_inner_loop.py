"""
Inner Loop测试脚本
验证完整的感知->ReAct->执行流程
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from datetime import datetime
from uuid import uuid4

from src.prome.core.schemas import State
from src.prome.core.logger import setup_logging, create_session_logger
from src.prome.loops.langchain_react_agent import ReactAgent
from src.prome.memory.json_vector_db import JSONVectorDB
from src.prome.skills.primitives.mock_actions import mock_grab, mock_analyze, mock_store, mock_observe


def test_json_vector_db():
    """测试JSON向量数据库"""
    print("\n" + "="*60)
    print("测试1: JSON向量数据库功能")
    print("="*60)
    
    db = JSONVectorDB("data/test_vector_db.json")
    
    print("\n1.1 存储测试数据")
    db.store("test_1", "抓取红色物体", {"type": "action", "success": True})
    db.store("test_2", "分析传感器数据", {"type": "action", "success": True})
    db.store("test_3", "存储分析结果", {"type": "action", "success": False})
    
    print(f"数据库中共有 {db.count()} 条记录")
    
    print("\n1.2 相似度检索测试")
    results = db.retrieve_similar("抓取物体", top_k=2)
    print(f"查询 '抓取物体' 的相似结果:")
    for i, result in enumerate(results, 1):
        print(f"  {i}. {result['content']} (相似度: {result['similarity']:.4f})")
    
    print("\n1.3 根据ID获取数据")
    item = db.get_by_id("test_1")
    if item:
        print(f"  ID: {item['id']}")
        print(f"  内容: {item['content']}")
        print(f"  元数据: {item['metadata']}")
    
    print("\n✓ JSON向量数据库测试完成\n")


def test_mock_actions():
    """测试模拟动作API"""
    print("\n" + "="*60)
    print("测试2: 模拟动作API功能")
    print("="*60)
    
    print("\n2.1 测试抓取功能")
    result = mock_grab(target="红色立方体", position={"x": 1.0, "y": 2.0, "z": 3.0})
    print(f"  结果: {result['message']}")
    print(f"  成功: {result['success']}")
    
    print("\n2.2 测试分析功能")
    result = mock_analyze(data_type="sensor_data", content="温度: 25.5°C, 湿度: 60%")
    print(f"  结果: {result['message']}")
    print(f"  分析置信度: {result['analysis']['confidence']}")
    
    print("\n2.3 测试存储功能")
    result = mock_store(data={"temperature": 25.5, "humidity": 60}, storage_type="database", label="环境数据")
    print(f"  结果: {result['message']}")
    print(f"  存储ID: {result['storage_id']}")
    
    print("\n✓ 模拟动作API测试完成\n")


def test_react_agent_basic():
    """测试ReAct智能体基本功能"""
    print("\n" + "="*60)
    print("测试3: ReAct智能体基本功能（不依赖LLM）")
    print("="*60)
    
    try:
        agent = ReactAgent("data/test_vector_db.json")
        
        print("\n3.1 测试感知环节")
        initial_state = State(
            state_id=uuid4(),
            timestamp=datetime.utcnow(),
            features={"location": "实验室", "status": "待命"},
            raw_context="需要抓取红色物体"
        )
        
        context = agent.perceive(initial_state)
        print(f"  感知到的上下文维度: {len(context)}")
        print(f"  当前状态: {context['current_state']}")
        
        print("\n3.2 测试推理环节")
        goal = "抓取红色物体并分析其特征"
        thought, reasoning_context = agent.reason(goal, context)
        print(f"  思考: {thought}")
        print(f"  可用技能: {reasoning_context['available_skills']}")
        
        print("\n3.3 测试执行环节")
        from langchain.schema import AgentAction
        test_action = AgentAction(
            tool="mock_grab",
            tool_input={"target": "红色物体", "position": {"x": 1.0, "y": 2.0, "z": 3.0}},
            log="测试抓取动作"
        )
        
        result = agent.execute(test_action, initial_state)
        print(f"  执行结果: {result['message']}")
        print(f"  成功: {result['success']}")
        
        print("\n✓ ReAct智能体基本功能测试完成\n")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}\n")
        import traceback
        traceback.print_exc()


def test_inner_loop_full():
    """测试完整的Inner Loop流程"""
    print("\n" + "="*60)
    print("测试4: 完整Inner Loop流程")
    print("="*60)
    
    try:
        setup_logging(log_level="INFO", log_file="logs/inner_loop_test.log")
        logger = create_session_logger()
        
        agent = ReactAgent("data/test_vector_db.json")
        
        initial_state = State(
            state_id=uuid4(),
            timestamp=datetime.utcnow(),
            features={
                "location": "实验室",
                "status": "待命",
                "available_objects": ["红色立方体", "蓝色球体", "绿色圆柱"]
            },
            raw_context="需要完成物体抓取和分析任务"
        )
        
        goal = "抓取红色立方体，分析其特征，并将结果存储到数据库"
        
        print(f"\n目标: {goal}")
        print(f"初始状态: {initial_state.features}")
        print("\n开始执行Inner Loop...\n")
        
        result = agent.run_inner_loop(initial_state, goal, max_iterations=3)
        
        print("\n" + "="*60)
        print("执行结果:")
        print("="*60)
        print(f"成功: {result['success']}")
        print(f"消息: {result['message']}")
        print(f"迭代次数: {result['iterations']}")
        
        if 'output' in result:
            print(f"\n最终输出:\n{result['output']}")
        
        print(f"\n执行历史:")
        for i, log in enumerate(result['execution_history'], 1):
            print(f"  {i}. {log['action']} - {'成功' if log['success'] else '失败'}")
        
        print("\n✓ 完整Inner Loop流程测试完成\n")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}\n")
        import traceback
        traceback.print_exc()


def test_simple_workflow():
    """测试简单工作流程（不依赖LLM API）"""
    print("\n" + "="*60)
    print("测试5: 简单工作流程演示")
    print("="*60)
    
    setup_logging(log_level="INFO")
    logger = create_session_logger()
    
    print("\n步骤1: 初始化向量数据库")
    db = JSONVectorDB("data/demo_vector_db.json")
    db.clear()
    
    print("\n步骤2: 存储初始上下文")
    db.store("context_1", "实验室环境，有红色立方体和蓝色球体", {"type": "environment"})
    db.store("context_2", "抓取任务需要精确定位", {"type": "requirement"})
    
    print("\n步骤3: 模拟感知环节")
    logger.log_perception(
        state_features={"location": "实验室", "status": "待命"},
        context_items=db.count()
    )
    
    print("\n步骤4: 模拟推理环节")
    logger.log_reasoning(
        thought="需要先观察环境，然后抓取目标物体",
        available_actions=["mock_grab", "mock_analyze", "mock_store", "mock_observe"]
    )
    
    print("\n步骤5: 模拟决策环节")
    logger.log_decision(action_name="mock_observe", parameters={"target": "环境"})
    
    print("\n步骤6: 模拟执行环节")
    result = mock_observe(target="实验室环境")
    logger.log_execution(
        action_name="mock_observe",
        success=result['success'],
        message=result['message']
    )
    
    print("\n步骤7: 继续执行其他动作")
    actions = [
        ("mock_grab", {"target": "红色立方体"}),
        ("mock_analyze", {"data_type": "object", "content": "红色立方体"}),
        ("mock_store", {"data": "分析结果", "storage_type": "database"})
    ]
    
    for action_name, params in actions:
        logger.log_decision(action_name=action_name, parameters=params)
        
        if action_name == "mock_grab":
            result = mock_grab(**params)
        elif action_name == "mock_analyze":
            result = mock_analyze(**params)
        elif action_name == "mock_store":
            result = mock_store(**params)
        
        logger.log_execution(
            action_name=action_name,
            success=result['success'],
            message=result['message']
        )
        
        db.store(
            item_id=f"action_{action_name}",
            content=f"{action_name}: {params}",
            metadata={"success": result['success']}
        )
    
    print("\n步骤8: 查看执行历史")
    all_items = db.get_all()
    print(f"\n数据库中共有 {len(all_items)} 条记录:")
    for item in all_items:
        print(f"  - {item['content']}")
    
    print("\n✓ 简单工作流程演示完成\n")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Inner Loop 完整测试套件")
    print("="*60)
    
    test_json_vector_db()
    test_mock_actions()
    test_react_agent_basic()
    test_simple_workflow()
    
    print("\n" + "="*60)
    print("测试套件执行完成")
    print("="*60)
    print("\n注意: 完整Inner Loop流程测试需要配置有效的LLM API密钥")
    print("如需运行完整测试，请确保.env文件中配置了有效的API密钥\n")


if __name__ == "__main__":
    run_all_tests()
