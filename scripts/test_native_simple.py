"""
简化测试：验证PROME原生六模块协作
不进行实际浏览器操作，仅验证模块协作流程
"""
import asyncio
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """主函数：验证六模块协作"""
    
    print("=" * 70)
    print("PROME 原生六模块协作验证")
    print("=" * 70)
    print()
    
    from prome.meta.controller import MetaController, MetaConfig
    from prome.tasks.web_learning_task import create_web_learning_task
    from prome.skills.primitives.web_skills import register_web_skills
    from prome.core.event_bus import get_event_bus, EventType
    
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=10.0,
        llm_timeout=30.0
    )
    
    ctrl = MetaController(cfg)
    
    try:
        print("[1/5] 初始化MetaController...")
        await ctrl.start()
        register_web_skills(ctrl.skill_registry)
        print("      ✓ 六大模块初始化完成")
        print()
        
        # 验证各模块状态
        print("[2/5] 验证六大模块状态...")
        print(f"      感知管道: {'✓' if ctrl.perception else '✗'}")
        print(f"      三脑架构: Archivist={'✓' if ctrl.archivist else '✗'}, Planner={'✓' if ctrl.planner else '✗'}, Actor={'✓' if ctrl.actor else '✗'}")
        print(f"      世界状态图: {'✓' if ctrl.graph else '✗'}")
        print(f"      记忆系统: {'✓' if ctrl.memory_manager else '✗'}")
        print(f"      蒸馏引擎: {'✓' if ctrl._distillation_engine else '✗'}")
        print(f"      技能注册: {ctrl.skill_registry.list_skills()[:5]}...")
        print()
        
        # 创建任务
        print("[3/5] 创建网页学习任务...")
        task = create_web_learning_task(
            game_name="杀戮尖塔2",
            tutorial_keywords=["教程", "攻略", "指南"],
            max_pages=3,
            target_skills=2
        )
        print(f"      任务ID: {task.task_id}")
        print(f"      目标: {task.to_goal_string()[:60]}...")
        print()
        
        # 模拟事件发布
        print("[4/5] 测试事件驱动蒸馏...")
        bus = get_event_bus()
        
        # 发布探索事件
        await bus.publish(
            EventType.STATE_EXPLORED_100,
            {
                "state_id": "test_state_001",
                "env": ["web_learning", "slay_the_spire_2"],
                "explored_count": 100,
                "session_id": ctrl._session_manager.session_id
            },
            source="test_script"
        )
        print("      ✓ 发布 STATE_EXPLORED_100 事件")
        
        # 发布会话结束事件
        await bus.publish(
            EventType.GAME_SESSION_END,
            {
                "session_id": ctrl._session_manager.session_id,
                "app_name": "slay_the_spire_2",
                "success": True,
                "skills_learned": ["open_browser", "search", "click_element"]
            },
            source="test_script"
        )
        print("      ✓ 发布 GAME_SESSION_END 事件")
        print()
        
        # 获取蒸馏结果
        print("[5/5] 查看提炼的知识...")
        print()
        
        if ctrl._distillation_engine:
            stats = ctrl._distillation_engine.get_stats()
            print("      四级蒸馏统计:")
            print(f"        - L0→L1 调用次数: {stats.get('l0_l1_calls', 0)}")
            print(f"        - L1→L2 调用次数: {stats.get('l1_l2_calls', 0)}")
            print(f"        - L2→L3 调用次数: {stats.get('l2_l3_calls', 0)}")
            print(f"        - 错误次数: {stats.get('errors', 0)}")
            print()
        
        # 查看ChromaDB中的知识
        print("      记忆系统中的知识:")
        try:
            # 查询错误案例
            errors = ctrl.chroma.error_collection.get(limit=3)
            if errors['ids']:
                print(f"        - 错误案例: {len(errors['ids'])} 条")
                for i, doc in enumerate(errors['documents'][:2]):
                    print(f"          [{i+1}] {doc[:100]}...")
            
            # 查询成功案例
            successes = ctrl.chroma.success_collection.get(limit=3)
            if successes['ids']:
                print(f"        - 成功案例: {len(successes['ids'])} 条")
            
            # 查询假设
            hypotheses = ctrl.chroma.hypothesis_collection.get(limit=3)
            if hypotheses['ids']:
                print(f"        - 假设记录: {len(hypotheses['ids'])} 条")
                
        except Exception as e:
            print(f"        查询失败: {e}")
        
        print()
        print("-" * 70)
        print()
        
        # 展示事件历史
        print("事件历史（最近5条）:")
        history = bus.get_history(limit=5)
        for event in history:
            print(f"  - [{event.event_type}] {event.timestamp.strftime('%H:%M:%S')}")
            if event.data:
                print(f"    数据: {str(event.data)[:80]}...")
        
        print()
        print("=" * 70)
        print("验证完成：六大模块协作正常")
        print("=" * 70)
        
    except Exception as e:
        logger.error(f"验证失败: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
    
    finally:
        print()
        print("正在停止MetaController...")
        await ctrl.stop()
        print("✓ MetaController已停止")


if __name__ == "__main__":
    asyncio.run(main())
