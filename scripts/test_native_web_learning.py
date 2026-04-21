"""
测试PROME原生六模块协作实现网页学习任务

六大模块协作流程：
1. 感知管道 (PerceptionPipeline) - 截屏、OCR识别网页内容
2. 三脑架构 (Archivist/Planner/Actor) - 记录状态、规划动作、执行操作
3. 世界状态图 (WorldStateGraph) - 存储网页状态、记录页面关系
4. 记忆系统 (MemoryManager) - 存储教程内容、检索相似案例
5. 三层循环 (ThreeLoopOrchestrator) - Inner执行、Middle分析、Outer学习
6. 四级蒸馏 (DistillationEngine) - L0→L1→L2→L3知识提炼
"""
import asyncio
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prome.meta.controller import MetaController, MetaConfig
from prome.tasks.web_learning_task import create_web_learning_task
from prome.skills.primitives.web_skills import register_web_skills

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """主函数：使用PROME原生六模块协作执行网页学习任务"""
    
    print("=" * 70)
    print("PROME 原生六模块协作 - 网页学习任务")
    print("=" * 70)
    print()
    print("六大模块职责：")
    print()
    print("1. 感知管道 (PerceptionPipeline)")
    print("   - 截屏捕获屏幕内容")
    print("   - YOLO检测UI元素（按钮、输入框、链接）")
    print("   - PaddleOCR识别网页文字")
    print("   - Simhash生成状态ID用于去重")
    print()
    print("2. 三脑架构 (Archivist/Planner/Actor)")
    print("   - Archivist: 记录每个网页状态和浏览动作")
    print("   - Planner: UCB算法选择最优动作（点击哪个链接）")
    print("   - Actor: 执行键鼠操作（点击、输入、滚动）")
    print()
    print("3. 世界状态图 (WorldStateGraph)")
    print("   - SQLite存储每个网页状态")
    print("   - 记录页面之间的跳转关系（边）")
    print("   - Simhash去重避免重复访问")
    print()
    print("4. 记忆系统 (MemoryManager)")
    print("   - ContextRAM: 短期记忆当前浏览上下文")
    print("   - ChromaDB: 向量存储教程内容")
    print("   - 检索相似教程或失败案例")
    print()
    print("5. 三层循环 (ThreeLoopOrchestrator)")
    print("   - Inner Loop: 执行网页浏览动作")
    print("   - Middle Loop: 分析浏览失败原因")
    print("   - Outer Loop: 学习新浏览技能")
    print()
    print("6. 四级蒸馏 (DistillationEngine)")
    print("   - L0: 原始浏览日志")
    print("   - L1: 房间知识（某类网站结构）")
    print("   - L2: 会话知识（本次学习总结）")
    print("   - L3: 跨游戏原则（通用学习策略）")
    print()
    print("-" * 70)
    print()
    
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=10.0,
        llm_timeout=30.0
    )
    
    ctrl = MetaController(cfg)
    
    try:
        print("[1/4] 初始化MetaController...")
        await ctrl.start()
        
        # 注册网页浏览技能
        register_web_skills(ctrl.skill_registry)
        print("      ✓ MetaController已启动")
        print("      ✓ 网页浏览技能已注册")
        print()
        
        print("[2/4] 创建网页学习任务...")
        task = create_web_learning_task(
            game_name="杀戮尖塔2",
            tutorial_keywords=["教程", "攻略", "指南", "新手"],
            max_pages=5,
            target_skills=3
        )
        print(f"      任务ID: {task.task_id}")
        print(f"      目标: {task.to_goal_string()[:60]}...")
        print()
        
        print("[3/4] 通过三层循环执行任务...")
        print()
        
        # 使用原生三层循环执行
        from prome.loops.orchestrator import ThreeLoopOrchestrator
        from prome.core.schemas import State
        
        orchestrator = ThreeLoopOrchestrator(
            memory_manager=ctrl.memory_manager,
            skill_registry=ctrl.skill_registry,
            llm_provider=ctrl._llm_provider,
            vector_db=ctrl.chroma,
            max_loop_cycles=10,
            inner_max_iterations=20,
            outer_success_threshold=0.7
        )
        
        # 初始状态
        initial_state = State(
            state_id="initial",
            features={
                "task_type": "web_learning",
                "game_name": "杀戮尖塔2"
            },
            raw_context=str(task.get_initial_context())
        )
        
        # 执行任务
        result = orchestrator.run_task(
            initial_state=initial_state,
            goal=task.to_goal_string(),
            task_type="web_learning"
        )
        
        print("-" * 70)
        print()
        print("[4/4] 任务结果:")
        print()
        print(f"  成功状态: {'✓ 成功' if result.get('success') else '✗ 失败'}")
        print(f"  循环次数: {result.get('cycles', 0)}")
        print(f"  技能学习: {result.get('skills_learned', [])}")
        print(f"  错误次数: {result.get('errors_encountered', 0)}")
        print(f"  假设生成: {result.get('hypotheses_generated', 0)}")
        print()
        
        # 检查完成状态
        completion = task.check_completion(initial_state, result.get("event_log", []))
        print("  完成检查:")
        print(f"    - 访问页面: {completion['pages_visited']}/{completion['max_pages']}")
        print(f"    - 学习技能: {completion['skills_learned']}/{completion['target_skills']}")
        print()
        
        print("-" * 70)
        print()
        
        # 获取世界状态图统计
        stats = ctrl.get_stats()
        print("世界状态图统计:")
        print(f"  - 探索状态数: {stats.get('exploration_count', 0)}")
        print(f"  - 当前状态: {stats.get('current_state', 'unknown')}")
        print()
        
        # 获取蒸馏统计
        if ctrl._distillation_engine:
            dist_stats = ctrl._distillation_engine.get_stats()
            print("四级蒸馏统计:")
            print(f"  - L0→L1 调用: {dist_stats.get('l0_l1_calls', 0)}")
            print(f"  - L1→L2 调用: {dist_stats.get('l1_l2_calls', 0)}")
            print(f"  - L2→L3 调用: {dist_stats.get('l2_l3_calls', 0)}")
            print(f"  - 错误次数: {dist_stats.get('errors', 0)}")
            print()
        
        if result.get('success'):
            print("✓ 网页学习任务完成！")
            print()
            print("知识已通过四级蒸馏系统提炼：")
            print("  L0 (原始日志) → L1 (房间知识) → L2 (会话知识) → L3 (跨游戏原则)")
        else:
            print("✗ 网页学习任务未完成")
            if result.get('event_log'):
                print()
                print("事件日志（最后5条）:")
                for event in result['event_log'][-5:]:
                    print(f"  - {event}")
        
    except Exception as e:
        logger.error(f"任务执行失败: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
    
    finally:
        print()
        print("正在停止MetaController...")
        await ctrl.stop()
        print("✓ MetaController已停止")
    
    print()
    print("=" * 70)
    print("测试结束")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
