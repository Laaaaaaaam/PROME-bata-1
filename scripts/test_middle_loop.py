"""
Middle Loop错误检索功能测试脚本
验证向量数据库错误检索和持续学习机制
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from datetime import datetime
from uuid import uuid4

from src.prome.core.schemas import State, Action, ExecutionLog
from src.prome.core.error_extractor import ErrorFeatureExtractor
from src.prome.memory.chroma_vector_db import ChromaVectorDB
from src.prome.loops.enhanced_middle_loop import EnhancedMiddleLoop
from src.prome.llm.provider import LLMProvider


def create_mock_execution_log(
    skill_name: str,
    parameters: dict,
    success: bool,
    error_delta: str = None,
    actual_feedback: dict = None
) -> ExecutionLog:
    """创建模拟执行日志"""
    state = State(
        state_id=uuid4(),
        timestamp=datetime.utcnow(),
        features={"location": "实验室", "status": "执行中"}
    )
    
    action = Action(
        action_id=uuid4(),
        skill_name=skill_name,
        parameters=parameters
    )
    
    return ExecutionLog(
        log_id=uuid4(),
        timestamp=datetime.utcnow(),
        pre_state=state,
        action=action,
        expected_outcome=f"执行{skill_name}成功",
        actual_feedback=actual_feedback or {"success": success},
        post_state=state,
        success=success,
        error_delta=error_delta
    )


def test_error_feature_extraction():
    """测试错误特征提取"""
    print("\n" + "="*60)
    print("测试1: 错误特征提取功能")
    print("="*60)
    
    extractor = ErrorFeatureExtractor()
    
    print("\n1.1 测试超时错误")
    log1 = create_mock_execution_log(
        skill_name="mock_grab",
        parameters={"target": "红色立方体"},
        success=False,
        error_delta="Timeout: execution time exceeded 30 seconds"
    )
    
    features1 = extractor.extract_features(log1)
    print(f"  错误类型: {features1['error_type']}")
    print(f"  错误类别: {features1['error_category']}")
    print(f"  严重性: {features1['severity']}")
    print(f"  关键词: {features1['error_keywords'][:5]}")
    
    print("\n1.2 测试参数错误")
    log2 = create_mock_execution_log(
        skill_name="mock_analyze",
        parameters={"data_type": "invalid_type"},
        success=False,
        error_delta="Invalid parameter: data_type must be one of ['text', 'image', 'sensor_data']"
    )
    
    features2 = extractor.extract_features(log2)
    print(f"  错误类型: {features2['error_type']}")
    print(f"  错误类别: {features2['error_category']}")
    print(f"  严重性: {features2['severity']}")
    
    print("\n1.3 测试错误比较")
    similarity = extractor.compare_errors(log1, log2)
    print(f"  两个错误的相似度: {similarity:.2%}")
    
    print("\n✓ 错误特征提取测试完成\n")


def test_chroma_vector_db():
    """测试ChromaDB向量数据库"""
    print("\n" + "="*60)
    print("测试2: ChromaDB向量数据库功能")
    print("="*60)
    
    db = ChromaVectorDB(persist_directory="data/test_chroma_db")
    db.clear_all()
    
    print("\n2.1 存储错误案例")
    error_log = create_mock_execution_log(
        skill_name="mock_grab",
        parameters={"target": "蓝色球体", "position": {"x": 10, "y": 20}},
        success=False,
        error_delta="Connection timeout: unable to reach target position"
    )
    
    error_id = db.store_error_case(error_log)
    print(f"  存储错误案例ID: {error_id}")
    
    print("\n2.2 存储成功案例")
    success_log = create_mock_execution_log(
        skill_name="mock_grab",
        parameters={"target": "红色立方体", "position": {"x": 1, "y": 2}},
        success=True,
        actual_feedback={"success": True, "message": "成功抓取"}
    )
    
    success_id = db.store_success_case(success_log)
    print(f"  存储成功案例ID: {success_id}")
    
    print("\n2.3 检索相似错误")
    similar_errors = db.retrieve_similar_errors(
        error_description="timeout when grabbing object",
        skill_name="mock_grab",
        n_results=3
    )
    
    print(f"  找到 {len(similar_errors)} 个相似错误")
    for i, error in enumerate(similar_errors, 1):
        print(f"    {i}. 相似度: {error['similarity']:.2%}")
        print(f"       技能: {error['metadata'].get('skill_name')}")
    
    print("\n2.4 检索成功解决方案")
    successful_solutions = db.retrieve_successful_solutions(
        skill_name="mock_grab",
        n_results=3
    )
    
    print(f"  找到 {len(successful_solutions)} 个成功案例")
    for i, solution in enumerate(successful_solutions, 1):
        print(f"    {i}. 相似度: {solution['similarity']:.2%}")
    
    print("\n2.5 获取统计信息")
    stats = db.get_error_statistics()
    print(f"  总错误数: {stats['total_errors']}")
    print(f"  总成功数: {stats['total_successes']}")
    print(f"  错误率: {stats['error_rate']:.2%}")
    
    print("\n✓ ChromaDB向量数据库测试完成\n")


def test_enhanced_middle_loop():
    """测试增强版Middle Loop"""
    print("\n" + "="*60)
    print("测试3: 增强版Middle Loop错误检索")
    print("="*60)
    
    try:
        db = ChromaVectorDB(persist_directory="data/test_chroma_db")
        db.clear_all()
        
        llm_provider = LLMProvider()
        middle_loop = EnhancedMiddleLoop(
            vector_db=db,
            llm_provider=llm_provider,
            similarity_threshold=0.6
        )
        
        print("\n3.1 存储历史错误案例")
        historical_errors = [
            create_mock_execution_log(
                skill_name="mock_grab",
                parameters={"target": "物体A"},
                success=False,
                error_delta="Timeout: execution exceeded time limit"
            ),
            create_mock_execution_log(
                skill_name="mock_grab",
                parameters={"target": "物体B"},
                success=False,
                error_delta="Connection timeout: network unreachable"
            ),
            create_mock_execution_log(
                skill_name="mock_analyze",
                parameters={"data_type": "invalid"},
                success=False,
                error_delta="Invalid parameter: data_type validation failed"
            )
        ]
        
        for error_log in historical_errors:
            db.store_error_case(error_log)
            print(f"  存储历史错误: {error_log.action.skill_name}")
        
        print("\n3.2 存储成功案例")
        success_cases = [
            create_mock_execution_log(
                skill_name="mock_grab",
                parameters={"target": "红色立方体"},
                success=True,
                actual_feedback={"success": True}
            ),
            create_mock_execution_log(
                skill_name="mock_analyze",
                parameters={"data_type": "text"},
                success=True,
                actual_feedback={"success": True}
            )
        ]
        
        for success_log in success_cases:
            db.store_success_case(success_log)
            print(f"  存储成功案例: {success_log.action.skill_name}")
        
        print("\n3.3 分析新错误")
        new_error_log = create_mock_execution_log(
            skill_name="mock_grab",
            parameters={"target": "绿色圆柱"},
            success=False,
            error_delta="Timeout: operation timed out after 30 seconds"
        )
        
        hypotheses, analysis_result = middle_loop.analyze_failure(new_error_log)
        
        print(f"\n  错误特征:")
        print(f"    类型: {analysis_result['error_features']['error_type']}")
        print(f"    类别: {analysis_result['error_features']['error_category']}")
        print(f"    严重性: {analysis_result['error_features']['severity']}")
        
        print(f"\n  找到 {len(analysis_result['similar_errors'])} 个相似错误")
        for i, error in enumerate(analysis_result['similar_errors'][:3], 1):
            print(f"    {i}. 相似度: {error['similarity']:.2%}")
        
        print(f"\n  找到 {len(analysis_result['successful_solutions'])} 个成功解决方案")
        
        print(f"\n  生成 {len(hypotheses)} 个假设:")
        for i, hypothesis in enumerate(hypotheses, 1):
            print(f"    {i}. {hypothesis.problem_statement[:50]}...")
            print(f"       解决方案: {hypothesis.proposed_solution[:60]}...")
        
        print("\n3.4 测试错误检索")
        similar_errors = middle_loop.find_similar_past_errors(
            error_description="timeout when executing grab operation",
            skill_name="mock_grab",
            min_similarity=0.5
        )
        
        print(f"  找到 {len(similar_errors)} 个相似度 >= 50% 的错误")
        
        print("\n3.5 测试解决方案推荐")
        recommendations = middle_loop.get_solution_recommendations(
            skill_name="mock_grab",
            error_type="timeout"
        )
        
        print(f"  成功案例数: {len(recommendations['successful_cases'])}")
        print(f"  模式建议数: {len(recommendations['pattern_suggestions'])}")
        print(f"  统计信息: {recommendations['statistics']}")
        
        print("\n✓ 增强版Middle Loop测试完成\n")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}\n")
        import traceback
        traceback.print_exc()


def test_continuous_learning():
    """测试持续学习机制"""
    print("\n" + "="*60)
    print("测试4: 持续学习机制")
    print("="*60)
    
    try:
        db = ChromaVectorDB(persist_directory="data/test_chroma_db")
        db.clear_all()
        
        llm_provider = LLMProvider()
        middle_loop = EnhancedMiddleLoop(
            vector_db=db,
            llm_provider=llm_provider
        )
        
        print("\n4.1 模拟错误发生和学习")
        error_log = create_mock_execution_log(
            skill_name="mock_store",
            parameters={"storage_type": "database"},
            success=False,
            error_delta="Permission denied: insufficient access rights"
        )
        
        hypotheses, _ = middle_loop.analyze_failure(error_log)
        print(f"  分析错误并生成 {len(hypotheses)} 个假设")
        
        print("\n4.2 模拟成功执行")
        success_log = create_mock_execution_log(
            skill_name="mock_store",
            parameters={"storage_type": "database", "permission": "admin"},
            success=True,
            actual_feedback={"success": True}
        )
        
        middle_loop.learn_from_success(success_log)
        print("  成功案例已学习并存储")
        
        print("\n4.3 再次遇到相似错误")
        similar_error_log = create_mock_execution_log(
            skill_name="mock_store",
            parameters={"storage_type": "database"},
            success=False,
            error_delta="Permission denied: access denied"
        )
        
        hypotheses, analysis = middle_loop.analyze_failure(similar_error_log)
        
        print(f"  找到 {len(analysis['similar_errors'])} 个相似错误")
        print(f"  找到 {len(analysis['successful_solutions'])} 个成功解决方案")
        
        print("\n4.4 查看统计信息")
        stats = middle_loop.get_error_statistics()
        print(f"  总错误数: {stats['total_errors']}")
        print(f"  总成功数: {stats['total_successes']}")
        print(f"  错误率: {stats['error_rate']:.2%}")
        
        print("\n✓ 持续学习机制测试完成\n")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}\n")
        import traceback
        traceback.print_exc()


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Middle Loop错误检索功能测试套件")
    print("="*60)
    
    test_error_feature_extraction()
    test_chroma_vector_db()
    test_enhanced_middle_loop()
    test_continuous_learning()
    
    print("\n" + "="*60)
    print("测试套件执行完成")
    print("="*60)
    print("\n注意: 部分测试需要配置有效的LLM API密钥")
    print("如需运行完整测试，请确保.env文件中配置了有效的API密钥\n")


if __name__ == "__main__":
    run_all_tests()
