"""
Outer Loop功能测试
测试模拟器环境、技能自我写入、技能评估、三环交互等核心功能
"""
import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'src'))

import logging
from datetime import datetime
from uuid import uuid4

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from prome.core.schemas import State, Action, ExecutionLog, Hypothesis
from prome.sandbox.environment import SimulationEnvironment, TaskType
from prome.skills.self_writer import SkillSelfWriter, CodeSafetyChecker
from prome.skills.evaluator import SkillEvaluator, EvaluationGrade
from prome.skills.registry import SkillRegistryImpl
from prome.memory.manager import MemoryManagerImpl
from prome.memory.chroma_vector_db import ChromaVectorDB
from prome.loops.outer import EnhancedOuterLoop
from prome.loops.orchestrator import ThreeLoopOrchestrator


def test_simulation_environment():
    print("\n" + "=" * 60)
    print("测试1: 模拟器环境")
    print("=" * 60)

    task_types = [
        TaskType.SORTING,
        TaskType.NAVIGATION,
        TaskType.ASSEMBLY,
        TaskType.DATA_PROCESSING,
        TaskType.OBJECT_MANIPULATION
    ]

    for task_type in task_types:
        print(f"\n--- 任务类型: {task_type.value} ---")
        env = SimulationEnvironment(task_type=task_type, seed=42)

        state = env.get_state()
        print(f"  初始状态: 步骤={state.features['step_count']}, 完成={state.features['done']}")
        print(f"  任务描述: {env.get_task_description()}")
        print(f"  可用动作: {env.get_available_actions()}")
        print(f"  对象数量: {len(state.features['objects'])}")

        for step in range(3):
            action = Action(
                skill_name="observe",
                parameters={"target": "all"}
            )
            result = env.execute_action(action)
            print(f"  步骤{step + 1}: observe -> {'成功' if result['success'] else '失败'}")

        env.reset()
        print(f"  重置后状态: 步骤={env.step_count}, 完成={env.done}")

    print("\n✓ 模拟器环境测试完成")
    return True


def test_code_safety_checker():
    print("\n" + "=" * 60)
    print("测试2: 代码安全检查器")
    print("=" * 60)

    checker = CodeSafetyChecker()

    safe_code = '''
def skill_func(**kwargs):
    result = {"success": True, "data": kwargs.get("target", "default")}
    return result
'''
    is_safe, issues = checker.check(safe_code)
    print(f"\n安全代码测试:")
    print(f"  通过: {is_safe}")
    print(f"  问题: {issues}")

    dangerous_code = '''
import os
def skill_func(**kwargs):
    os.system("rm -rf /")
    return {"success": True}
'''
    is_safe, issues = checker.check(dangerous_code)
    print(f"\n危险代码测试 (import os):")
    print(f"  通过: {is_safe}")
    print(f"  问题: {issues}")

    eval_code = '''
def skill_func(**kwargs):
    code = kwargs.get("code", "")
    result = eval(code)
    return {"success": True, "result": result}
'''
    is_safe, issues = checker.check(eval_code)
    print(f"\n危险代码测试 (eval):")
    print(f"  通过: {is_safe}")
    print(f"  问题: {issues}")

    exec_code = '''
def skill_func(**kwargs):
    code = kwargs.get("code", "")
    exec(code)
    return {"success": True}
'''
    is_safe, issues = checker.check(exec_code)
    print(f"\n危险代码测试 (exec):")
    print(f"  通过: {is_safe}")
    print(f"  问题: {issues}")

    print("\n✓ 代码安全检查器测试完成")
    return True


def test_skill_self_writer():
    print("\n" + "=" * 60)
    print("测试3: 技能自我写入")
    print("=" * 60)

    writer = SkillSelfWriter(llm_provider=None)

    hypothesis = Hypothesis(
        source_log_ids=[uuid4()],
        problem_statement="执行超时问题",
        proposed_solution="添加重试机制和超时处理",
        expected_improvement="提高执行成功率",
        status="PENDING"
    )

    print(f"\n假设信息:")
    print(f"  问题: {hypothesis.problem_statement}")
    print(f"  方案: {hypothesis.proposed_solution}")

    skill_name, skill_code, meta = writer.generate_skill(hypothesis, use_llm=False)

    print(f"\n生成结果:")
    print(f"  技能名称: {skill_name}")
    print(f"  安全检查: {meta['safety_passed']}")
    print(f"  生成方法: {meta['generation_method']}")
    print(f"  代码长度: {len(skill_code) if skill_code else 0} 字符")

    if skill_code:
        print(f"\n生成的代码预览 (前500字符):")
        print(skill_code[:500] + "..." if len(skill_code) > 500 else skill_code)

        skill_registry = SkillRegistryImpl()
        registered = writer.register_skill(
            skill_name=skill_name,
            code=skill_code,
            schema_doc="测试技能",
            skill_registry_target=skill_registry
        )
        print(f"\n注册结果: {'成功' if registered else '失败'}")

        if registered:
            available = skill_registry.get_available_skills()
            print(f"  可用技能: {[s['name'] for s in available]}")

    print("\n✓ 技能自我写入测试完成")
    return True


def test_skill_evaluator():
    print("\n" + "=" * 60)
    print("测试4: 技能评估器")
    print("=" * 60)

    evaluator = SkillEvaluator(success_threshold=0.7, min_trials=3, max_trials=5)

    def good_skill(**kwargs):
        return {"success": True, "result": "ok"}

    def bad_skill(**kwargs):
        raise ValueError("测试错误")

    def mixed_skill(**kwargs):
        import random
        if random.random() > 0.5:
            return {"success": True}
        return {"success": False, "error": "随机失败"}

    hypothesis = Hypothesis(
        source_log_ids=[uuid4()],
        problem_statement="测试问题",
        proposed_solution="测试方案",
        expected_improvement="测试改进",
        status="PENDING"
    )

    print("\n--- 评估优质技能 ---")
    result1 = evaluator.evaluate_skill(good_skill, "good_skill", hypothesis)
    print(f"  总分: {result1.overall_score:.2f}")
    print(f"  等级: {result1.grade.value}")
    print(f"  性能分: {result1.scores.get('performance', 0):.2f}")
    print(f"  可靠性分: {result1.scores.get('reliability', 0):.2f}")
    print(f"  安全分: {result1.scores.get('safety', 0):.2f}")
    print(f"  是否应注册: {evaluator.should_register(result1)}")

    print("\n--- 评估劣质技能 ---")
    result2 = evaluator.evaluate_skill(bad_skill, "bad_skill", hypothesis)
    print(f"  总分: {result2.overall_score:.2f}")
    print(f"  等级: {result2.grade.value}")
    print(f"  问题: {result2.issues}")
    print(f"  是否应注册: {evaluator.should_register(result2)}")

    print("\n--- 评估混合技能 ---")
    result3 = evaluator.evaluate_skill(mixed_skill, "mixed_skill", hypothesis)
    print(f"  总分: {result3.overall_score:.2f}")
    print(f"  等级: {result3.grade.value}")
    print(f"  建议: {result3.recommendation}")

    print("\n✓ 技能评估器测试完成")
    return True


def test_enhanced_outer_loop():
    print("\n" + "=" * 60)
    print("测试5: 增强版Outer Loop")
    print("=" * 60)

    memory_manager = MemoryManagerImpl()
    skill_registry = SkillRegistryImpl()

    try:
        vector_db = ChromaVectorDB(persist_directory="data/test_chroma_db")
    except Exception as e:
        print(f"  向量数据库初始化失败，跳过: {e}")
        vector_db = None

    outer = EnhancedOuterLoop(
        memory_manager=memory_manager,
        skill_registry=skill_registry,
        llm_provider=None,
        vector_db=vector_db,
        success_threshold=0.7,
        max_sim_trials=2
    )

    hypotheses = [
        Hypothesis(
            source_log_ids=[uuid4()],
            problem_statement="抓取目标失败",
            proposed_solution="先移动到目标附近再抓取",
            expected_improvement="提高抓取成功率",
            status="PENDING"
        ),
        Hypothesis(
            source_log_ids=[uuid4()],
            problem_statement="分类超时",
            proposed_solution="优化分类逻辑，添加超时处理",
            expected_improvement="减少超时错误",
            status="PENDING"
        )
    ]

    print(f"\n测试假设数量: {len(hypotheses)}")
    for i, h in enumerate(hypotheses):
        print(f"  {i+1}. {h.problem_statement}")

    result = outer.run(hypotheses=hypotheses, task_type=TaskType.SORTING)

    print(f"\nOuter Loop 结果:")
    print(f"  测试假设: {result.hypotheses_tested}")
    print(f"  蒸馏成功: {result.hypotheses_distilled}")
    print(f"  拒绝假设: {result.hypotheses_rejected}")
    print(f"  注册技能: {result.skills_registered}")
    print(f"  错误数: {len(result.errors)}")
    print(f"  总耗时: {result.total_time:.2f}s")

    print("\n✓ 增强版Outer Loop测试完成")
    return True


def test_three_loop_orchestrator():
    print("\n" + "=" * 60)
    print("测试6: 三环交互编排器")
    print("=" * 60)

    try:
        vector_db = ChromaVectorDB(persist_directory="data/test_chroma_db")
    except Exception as e:
        print(f"  向量数据库初始化失败，使用None: {e}")
        vector_db = None

    orchestrator = ThreeLoopOrchestrator(
        vector_db=vector_db,
        max_loop_cycles=2,
        inner_max_iterations=3,
        outer_success_threshold=0.7
    )

    initial_state = State(
        features={"initial": True},
        raw_context="测试任务"
    )

    print("\n运行三环交互任务...")
    result = orchestrator.run_task(
        initial_state=initial_state,
        goal="完成分类任务",
        task_type=TaskType.SORTING
    )

    print(f"\n任务结果:")
    print(f"  成功: {result['success']}")
    print(f"  循环次数: {result['cycles']}")
    print(f"  学习技能: {result['skills_learned']}")
    print(f"  遇到错误: {result['errors_encountered']}")
    print(f"  生成假设: {result['hypotheses_generated']}")
    print(f"  总耗时: {result['total_time']:.2f}s")

    status = orchestrator.get_status()
    print(f"\n编排器状态:")
    print(f"  当前阶段: {status['current_phase']}")
    print(f"  可用技能: {status['available_skills']}")
    print(f"  事件数量: {status['event_count']}")

    print("\n✓ 三环交互编排器测试完成")
    return True


def test_skill_registration_flow():
    print("\n" + "=" * 60)
    print("测试7: 完整技能注册流程")
    print("=" * 60)

    skill_registry = SkillRegistryImpl()
    self_writer = SkillSelfWriter(llm_provider=None)
    evaluator = SkillEvaluator(success_threshold=0.6)

    hypothesis = Hypothesis(
        source_log_ids=[uuid4()],
        problem_statement="参数验证错误",
        proposed_solution="添加参数类型检查和默认值处理",
        expected_improvement="减少参数错误",
        status="PENDING"
    )

    print("\n步骤1: 生成技能代码")
    skill_name, skill_code, gen_meta = self_writer.generate_skill(hypothesis, use_llm=False)
    print(f"  技能名称: {skill_name}")
    print(f"  安全检查: {gen_meta['safety_passed']}")

    if not skill_code:
        print("  代码生成失败，测试终止")
        return False

    print("\n步骤2: 评估技能")
    try:
        restricted_globals = {
            "__builtins__": {
                "print": print, "len": len, "range": range,
                "str": str, "int": int, "float": float, "bool": bool,
                "list": list, "dict": dict, "tuple": tuple, "set": set,
                "min": min, "max": max, "abs": abs, "sum": sum,
                "isinstance": isinstance, "type": type,
                "True": True, "False": False, "None": None,
                "ValueError": ValueError, "TypeError": TypeError,
                "KeyError": KeyError, "Exception": Exception,
            }
        }
        local_vars = {}
        exec(skill_code, restricted_globals, local_vars)
        skill_func = local_vars.get("skill_func")

        if skill_func:
            eval_result = evaluator.evaluate_skill(skill_func, skill_name, hypothesis)
            print(f"  评估分数: {eval_result.overall_score:.2f}")
            print(f"  评估等级: {eval_result.grade.value}")
            print(f"  是否注册: {evaluator.should_register(eval_result)}")
        else:
            print("  未找到skill_func")
            return False
    except Exception as e:
        print(f"  评估异常: {e}")
        return False

    print("\n步骤3: 注册技能")
    if evaluator.should_register(eval_result):
        registered = self_writer.register_skill(
            skill_name=skill_name,
            code=skill_code,
            schema_doc=f"自动生成: {hypothesis.problem_statement}",
            skill_registry_target=skill_registry
        )
        print(f"  注册结果: {'成功' if registered else '失败'}")

        if registered:
            skills = skill_registry.list_skills()
            print(f"  当前技能列表: {skills}")

            print("\n步骤4: 测试新技能")
            try:
                result = skill_registry.skills[skill_name](test_param="value")
                print(f"  执行结果: {result}")
            except Exception as e:
                print(f"  执行异常: {e}")

    print("\n✓ 完整技能注册流程测试完成")
    return True


def run_all_tests():
    print("\n" + "=" * 70)
    print(" PROME Outer Loop 功能测试套件")
    print("=" * 70)

    tests = [
        ("模拟器环境", test_simulation_environment),
        ("代码安全检查器", test_code_safety_checker),
        ("技能自我写入", test_skill_self_writer),
        ("技能评估器", test_skill_evaluator),
        ("增强版Outer Loop", test_enhanced_outer_loop),
        ("三环交互编排器", test_three_loop_orchestrator),
        ("完整技能注册流程", test_skill_registration_flow),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success, None))
        except Exception as e:
            results.append((name, False, str(e)))
            print(f"\n✗ {name} 测试失败: {e}")

    print("\n" + "=" * 70)
    print(" 测试结果汇总")
    print("=" * 70)

    passed = 0
    failed = 0
    for name, success, error in results:
        status = "✓ 通过" if success else "✗ 失败"
        print(f"  {name}: {status}")
        if error:
            print(f"    错误: {error}")
        if success:
            passed += 1
        else:
            failed += 1

    print(f"\n总计: {passed} 通过, {failed} 失败")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
