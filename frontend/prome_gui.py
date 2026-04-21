"""
PROME主程序图形化交互界面
全面集成所有核心功能模块与辅助功能
"""
from flask import Flask, render_template, jsonify, request, Response, send_from_directory
from flask_cors import CORS
import json
import time
import asyncio
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prome.core import (
    AsyncOrchestrator,
    SchedulerConfig,
    PoolConfig,
    TaskPriority,
    TaskType,
    RetryPolicy,
    get_orchestrator
)
from prome.core.performance_monitor import PerformanceMonitor
from prome.loops.orchestrator import ThreeLoopOrchestrator, LoopPhase
from prome.memory.manager import MemoryManagerImpl
from prome.memory.chroma_vector_db import ChromaVectorDB
from prome.skills.registry import SkillRegistryImpl
from prome.skills.primitives.mock_actions import get_all_skills, get_skill_schemas
from prome.llm.provider import LLMProvider
from prome.rl.visualization import Visualizer, MetricsTracker

logger = logging.getLogger(__name__)

app = Flask(__name__,
            template_folder='../frontend/templates',
            static_folder='../frontend/static')

app.jinja_env.variable_start_string = '[['
app.jinja_env.variable_end_string = ']]'

CORS(app)

orchestrator = None
three_loop_orchestrator = None
memory_manager = None
skill_registry = None
llm_provider = None
vector_db = None
rl_metrics_tracker = None

config_store = {
    "max_concurrent_tasks": 10,
    "enable_priority_queue": True,
    "enable_dependency_resolution": True,
    "enable_auto_retry": True,
    "default_timeout": 300.0,
    "max_loop_cycles": 5,
    "inner_max_iterations": 5,
    "outer_success_threshold": 0.7,
    "theme": "dark",
    "refresh_interval": 2,
    "notifications_enabled": True,
    "auto_start": False
}

user_preferences = {
    "theme": "dark",
    "layout": "default",
    "refresh_interval": 2,
    "notifications": True,
    "language": "zh-CN",
    "chart_animation": True,
    "compact_mode": False,
    "show_tips": True
}

system_state = {
    "running": False,
    "current_phase": "idle",
    "cycle_count": 0,
    "skills_learned": [],
    "errors_encountered": 0,
    "hypotheses_generated": 0,
    "uptime_start": None
}

event_history: List[Dict[str, Any]] = []
alert_list: List[Dict[str, Any]] = []


def init_components():
    """初始化所有组件"""
    global orchestrator, three_loop_orchestrator, memory_manager, skill_registry
    global llm_provider, vector_db, rl_metrics_tracker
    
    if orchestrator is None:
        config = SchedulerConfig(
            max_concurrent_tasks=config_store["max_concurrent_tasks"],
            enable_priority_queue=config_store["enable_priority_queue"],
            enable_dependency_resolution=config_store["enable_dependency_resolution"],
            enable_auto_retry=config_store["enable_auto_retry"],
            default_timeout=config_store["default_timeout"]
        )
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        logger.info("异步编排器已初始化")
    
    if memory_manager is None:
        memory_manager = MemoryManagerImpl()
        logger.info("记忆管理器已初始化")
    
    if skill_registry is None:
        skill_registry = SkillRegistryImpl()
        default_skills = get_all_skills()
        default_schemas = get_skill_schemas()
        for name, func in default_skills.items():
            skill_registry.register_skill(name, func)
            skill_registry.skill_schemas[name] = default_schemas.get(name, {})
        logger.info(f"技能注册表已初始化，注册了 {len(default_skills)} 个默认技能")
    
    if rl_metrics_tracker is None:
        rl_metrics_tracker = MetricsTracker()
        logger.info("RL指标追踪器已初始化")
    
    try:
        if vector_db is None:
            vector_db = ChromaVectorDB()
            logger.info("向量数据库已初始化")
    except Exception as e:
        logger.warning(f"向量数据库初始化失败: {e}")
    
    try:
        if llm_provider is None:
            llm_provider = LLMProvider()
            logger.info("LLM提供商已初始化")
    except Exception as e:
        logger.warning(f"LLM提供商初始化失败: {e}")
    
    return {
        "orchestrator": orchestrator,
        "memory_manager": memory_manager,
        "skill_registry": skill_registry,
        "llm_provider": llm_provider,
        "vector_db": vector_db,
        "rl_metrics_tracker": rl_metrics_tracker
    }


def init_three_loop_orchestrator():
    """初始化三环编排器"""
    global three_loop_orchestrator
    
    components = init_components()
    
    if three_loop_orchestrator is None:
        three_loop_orchestrator = ThreeLoopOrchestrator(
            memory_manager=components["memory_manager"],
            skill_registry=components["skill_registry"],
            llm_provider=components["llm_provider"],
            vector_db=components["vector_db"],
            max_loop_cycles=config_store["max_loop_cycles"],
            inner_max_iterations=config_store["inner_max_iterations"],
            outer_success_threshold=config_store["outer_success_threshold"]
        )
        logger.info("三环编排器已初始化")
    
    return three_loop_orchestrator


def add_alert(alert_type: str, message: str, details: Dict = None):
    """添加告警"""
    alert = {
        "type": alert_type,
        "message": message,
        "details": details or {},
        "timestamp": datetime.utcnow().isoformat()
    }
    alert_list.append(alert)
    if len(alert_list) > 100:
        alert_list.pop(0)
    logger.warning(f"告警: [{alert_type}] {message}")


def add_event(event_type: str, data: Dict):
    """添加事件"""
    event = {
        "type": event_type,
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    }
    event_history.append(event)
    if len(event_history) > 500:
        event_history.pop(0)


@app.route('/')
def index():
    """主页"""
    return render_template('prome_dashboard.html')


@app.route('/api/system/status', methods=['GET'])
def get_system_status():
    """获取系统整体状态"""
    try:
        components = init_components()
        
        status = {
            "running": system_state["running"],
            "uptime": (datetime.utcnow() - system_state["uptime_start"]).total_seconds() if system_state["uptime_start"] else 0,
            "current_phase": system_state["current_phase"],
            "cycle_count": system_state["cycle_count"],
            "components": {
                "orchestrator": orchestrator is not None and orchestrator._running,
                "memory_manager": memory_manager is not None,
                "skill_registry": skill_registry is not None,
                "llm_provider": llm_provider is not None,
                "vector_db": vector_db is not None,
                "three_loop": three_loop_orchestrator is not None
            },
            "skills_learned": system_state["skills_learned"],
            "errors_encountered": system_state["errors_encountered"],
            "hypotheses_generated": system_state["hypotheses_generated"]
        }
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/system/start', methods=['POST'])
def start_system():
    """启动系统"""
    try:
        init_three_loop_orchestrator()
        
        system_state["running"] = True
        system_state["uptime_start"] = datetime.utcnow()
        
        add_event("system_start", {"config": config_store})
        
        return jsonify({
            "success": True,
            "message": "系统已启动"
        })
    except Exception as e:
        add_alert("error", f"系统启动失败: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/system/stop', methods=['POST'])
def stop_system():
    """停止系统"""
    try:
        system_state["running"] = False
        system_state["current_phase"] = "idle"
        
        add_event("system_stop", {})
        
        return jsonify({
            "success": True,
            "message": "系统已停止"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/orchestrator/status', methods=['GET'])
def get_orchestrator_status():
    """获取异步编排器状态"""
    try:
        components = init_components()
        status = orchestrator.get_status()
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/orchestrator/metrics', methods=['GET'])
def get_orchestrator_metrics():
    """获取编排器性能指标"""
    try:
        components = init_components()
        metrics = orchestrator.get_performance_metrics()
        
        return jsonify({
            "success": True,
            "data": metrics
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    try:
        components = init_components()
        
        tasks = []
        for task_id, task in orchestrator._tasks.items():
            task_info = {
                "task_id": str(task.task_id),
                "name": task.name,
                "status": task.status.value,
                "priority": task.priority.name,
                "type": task.task_type.value,
                "created_at": task.created_at.isoformat() if task.created_at else None,
                "started_at": task.started_at.isoformat() if task.started_at else None,
                "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                "retry_count": task.retry_count,
                "error": task.error
            }
            tasks.append(task_info)
        
        return jsonify({
            "success": True,
            "data": {
                "tasks": tasks,
                "total": len(tasks)
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tasks', methods=['POST'])
def submit_task():
    """提交新任务"""
    try:
        data = request.json
        components = init_components()
        
        task_type_str = data.get('task_type', 'COMPUTE')
        task_type = TaskType[task_type_str]
        
        priority_str = data.get('priority', 'MEDIUM')
        priority = TaskPriority[priority_str]
        
        timeout = data.get('timeout', 300.0)
        
        retry_policy_data = data.get('retry_policy', {})
        retry_policy = RetryPolicy(
            max_retries=retry_policy_data.get('max_retries', 3),
            retry_delay=retry_policy_data.get('retry_delay', 1.0),
            exponential_backoff=retry_policy_data.get('exponential_backoff', True)
        ) if retry_policy_data else None
        
        dependencies = data.get('dependencies', [])
        
        def sample_task():
            time.sleep(2)
            return {"result": "success", "timestamp": datetime.utcnow().isoformat()}
        
        task_id = orchestrator.submit(
            sample_task,
            name=data.get('name', 'sample_task'),
            priority=priority,
            task_type=task_type,
            timeout=timeout,
            retry_policy=retry_policy,
            dependencies=dependencies
        )
        
        add_event("task_submitted", {"task_id": task_id, "name": data.get('name')})
        
        return jsonify({
            "success": True,
            "data": {
                "task_id": task_id
            }
        })
    except Exception as e:
        add_alert("error", f"提交任务失败: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    try:
        components = init_components()
        task = orchestrator.get_task(task_id)
        
        if task is None:
            return jsonify({
                "success": False,
                "error": "Task not found"
            }), 404
        
        task_info = {
            "task_id": str(task.task_id),
            "name": task.name,
            "description": task.description,
            "status": task.status.value,
            "priority": task.priority.name,
            "type": task.task_type.value,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "retry_count": task.retry_count,
            "error": task.error,
            "timeout": task.timeout,
            "dependencies": [str(dep.depends_on_task_id) for dep in task.dependencies],
            "tags": task.tags,
            "metadata": task.metadata
        }
        
        result = orchestrator.get_result(task_id, timeout=0.1)
        if result:
            task_info["result"] = {
                "success": result.success,
                "result": str(result.result) if result.result else None,
                "execution_time": result.execution_time
            }
        
        return jsonify({
            "success": True,
            "data": task_info
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tasks/<task_id>/cancel', methods=['POST'])
def cancel_task(task_id):
    """取消任务"""
    try:
        components = init_components()
        success = orchestrator.cancel(task_id)
        
        if success:
            add_event("task_cancelled", {"task_id": task_id})
        
        return jsonify({
            "success": success,
            "data": {
                "task_id": task_id,
                "cancelled": success
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/threeloop/status', methods=['GET'])
def get_threeloop_status():
    """获取三环编排器状态"""
    try:
        if three_loop_orchestrator is None:
            return jsonify({
                "success": True,
                "data": {
                    "initialized": False,
                    "current_phase": "idle",
                    "cycle_count": 0,
                    "skills_learned": [],
                    "available_skills": []
                }
            })
        
        status = three_loop_orchestrator.get_status()
        status["initialized"] = True
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/threeloop/run', methods=['POST'])
def run_threeloop_task():
    """运行三环循环任务"""
    try:
        data = request.json
        orch = init_three_loop_orchestrator()
        
        from prome.core.schemas import State
        from prome.sandbox.environment import TaskType
        
        goal = data.get('goal', '完成测试任务')
        task_type_str = data.get('task_type', 'SORTING')
        
        try:
            task_type = TaskType[task_type_str]
        except:
            task_type = TaskType.SORTING
        
        initial_state = State(
            features={
                "task_type": task_type.value,
                "objects": {},
                "environment": {}
            }
        )
        
        def run_async_task():
            try:
                result = orch.run_task(initial_state, goal, task_type)
                system_state["cycle_count"] = result.get("cycles", 0)
                system_state["skills_learned"] = result.get("skills_learned", [])
                system_state["errors_encountered"] = result.get("errors_encountered", 0)
                system_state["hypotheses_generated"] = result.get("hypotheses_generated", 0)
                add_event("threeloop_completed", result)
            except Exception as e:
                add_alert("error", f"三环任务执行失败: {str(e)}")
        
        thread = threading.Thread(target=run_async_task, daemon=True)
        thread.start()
        
        add_event("threeloop_started", {"goal": goal, "task_type": task_type_str})
        
        return jsonify({
            "success": True,
            "message": "三环任务已启动"
        })
    except Exception as e:
        add_alert("error", f"启动三环任务失败: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/threeloop/events', methods=['GET'])
def get_threeloop_events():
    """获取三环事件日志"""
    try:
        if three_loop_orchestrator is None:
            return jsonify({
                "success": True,
                "data": {"events": []}
            })
        
        events = three_loop_orchestrator.get_event_log()
        
        return jsonify({
            "success": True,
            "data": {"events": events}
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/memory/status', methods=['GET'])
def get_memory_status():
    """获取记忆系统状态"""
    try:
        components = init_components()
        
        status = {
            "context_ram": {
                "log_count": len(components["memory_manager"].context._execution_logs) if hasattr(components["memory_manager"].context, '_execution_logs') else 0,
                "hypothesis_count": len(components["memory_manager"].context._hypotheses) if hasattr(components["memory_manager"].context, '_hypotheses') else 0
            },
            "vector_db": {
                "available": components["vector_db"] is not None,
                "type": "ChromaDB" if components["vector_db"] else "None"
            },
            "graph_db": {
                "available": hasattr(components["memory_manager"].graph_db, '_connected') if components["memory_manager"].graph_db else False
            }
        }
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/memory/logs', methods=['GET'])
def get_memory_logs():
    """获取执行日志"""
    try:
        components = init_components()
        limit = request.args.get('limit', 50, type=int)
        
        logs = components["memory_manager"].context.get_recent_execution_logs(limit)
        
        log_list = []
        for log in logs:
            log_list.append({
                "log_id": str(log.log_id),
                "action": log.action.skill_name if log.action else None,
                "success": log.success,
                "error": log.error_delta,
                "timestamp": log.timestamp.isoformat() if hasattr(log, 'timestamp') else None
            })
        
        return jsonify({
            "success": True,
            "data": {"logs": log_list, "total": len(log_list)}
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/memory/hypotheses', methods=['GET'])
def get_hypotheses():
    """获取假设列表"""
    try:
        components = init_components()
        status = request.args.get('status', None)
        
        hypotheses = components["memory_manager"].retrieve_hypotheses(status)
        
        hypothesis_list = []
        for h in hypotheses:
            hypothesis_list.append({
                "hypothesis_id": str(h.hypothesis_id),
                "problem_statement": h.problem_statement,
                "proposed_solution": h.proposed_solution,
                "status": h.status,
                "created_at": h.created_at.isoformat() if hasattr(h, 'created_at') else None
            })
        
        return jsonify({
            "success": True,
            "data": {"hypotheses": hypothesis_list, "total": len(hypothesis_list)}
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/skills', methods=['GET'])
def get_skills():
    """获取技能列表"""
    try:
        components = init_components()
        
        skills = components["skill_registry"].get_available_skills()
        
        return jsonify({
            "success": True,
            "data": {"skills": skills, "total": len(skills)}
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/skills/register', methods=['POST'])
def register_skill():
    """注册新技能"""
    try:
        data = request.json
        components = init_components()
        
        skill_name = data.get('name')
        skill_code = data.get('code')
        schema_doc = data.get('schema', '')
        
        success = components["skill_registry"].register_new_skill(skill_name, skill_code, schema_doc)
        
        if success:
            add_event("skill_registered", {"skill_name": skill_name})
            system_state["skills_learned"].append(skill_name)
        
        return jsonify({
            "success": success,
            "message": "技能注册成功" if success else "技能注册失败"
        })
    except Exception as e:
        add_alert("error", f"技能注册失败: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/llm/status', methods=['GET'])
def get_llm_status():
    """获取LLM状态"""
    try:
        components = init_components()
        
        status = {
            "available": components["llm_provider"] is not None,
            "model": getattr(components["llm_provider"], 'model', 'unknown') if components["llm_provider"] else None,
            "cache_stats": {}
        }
        
        if components["llm_provider"] and hasattr(components["llm_provider"], '_cache'):
            cache = components["llm_provider"]._cache
            status["cache_stats"] = {
                "size": len(cache) if hasattr(cache, '__len__') else 0
            }
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/rl/status', methods=['GET'])
def get_rl_status():
    """获取强化学习状态"""
    try:
        components = init_components()
        
        summary = components["rl_metrics_tracker"].get_summary() if components["rl_metrics_tracker"] else {}
        
        status = {
            "tracker_available": components["rl_metrics_tracker"] is not None,
            "metrics": summary
        }
        
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/rl/visualize', methods=['GET'])
def get_rl_visualization():
    """获取RL可视化数据"""
    try:
        components = init_components()
        
        viz_type = request.args.get('type', 'learning_curve')
        
        if components["rl_metrics_tracker"] is None:
            return jsonify({
                "success": True,
                "data": {"visualization": "No data available"}
            })
        
        if viz_type == 'learning_curve':
            viz = Visualizer.plot_learning_curve(
                components["rl_metrics_tracker"].episode_rewards,
                title="学习曲线"
            )
        elif viz_type == 'exploration':
            viz = Visualizer.plot_exploration_rate(
                components["rl_metrics_tracker"].exploration_rates
            )
        elif viz_type == 'actions':
            viz = Visualizer.plot_action_distribution(
                components["rl_metrics_tracker"].action_counts
            )
        else:
            viz = "Unknown visualization type"
        
        return jsonify({
            "success": True,
            "data": {"visualization": viz}
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/pools', methods=['GET'])
def get_pools():
    """获取资源池状态"""
    try:
        components = init_components()
        status = orchestrator.get_status()
        pools = status.get('pool_stats', {})
        
        return jsonify({
            "success": True,
            "data": pools
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置"""
    return jsonify({
        "success": True,
        "data": {
            "system": config_store,
            "preferences": user_preferences
        }
    })


@app.route('/api/config', methods=['PUT'])
def update_config():
    """更新配置"""
    try:
        global orchestrator
        data = request.json
        
        if 'system' in data:
            for key in config_store:
                if key in data['system']:
                    config_store[key] = data['system'][key]
        
        if 'preferences' in data:
            for key in user_preferences:
                if key in data['preferences']:
                    user_preferences[key] = data['preferences'][key]
        
        add_event("config_updated", {"config": config_store, "preferences": user_preferences})
        
        return jsonify({
            "success": True,
            "data": {
                "system": config_store,
                "preferences": user_preferences
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """获取告警列表"""
    limit = request.args.get('limit', 50, type=int)
    
    return jsonify({
        "success": True,
        "data": {
            "alerts": alert_list[-limit:],
            "total": len(alert_list)
        }
    })


@app.route('/api/alerts/clear', methods=['POST'])
def clear_alerts():
    """清除告警"""
    global alert_list
    alert_list = []
    
    return jsonify({
        "success": True,
        "message": "告警已清除"
    })


@app.route('/api/events', methods=['GET'])
def get_events():
    """获取事件历史"""
    limit = request.args.get('limit', 100, type=int)
    
    return jsonify({
        "success": True,
        "data": {
            "events": event_history[-limit:],
            "total": len(event_history)
        }
    })


@app.route('/api/stream')
def stream():
    """SSE流式更新"""
    def generate():
        components = init_components()
        while True:
            try:
                orch_status = orchestrator.get_status() if orchestrator else {}
                metrics = orchestrator.get_performance_metrics() if orchestrator else {}
                
                data = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "system": {
                        "running": system_state["running"],
                        "phase": system_state["current_phase"],
                        "cycle": system_state["cycle_count"]
                    },
                    "orchestrator": {
                        "total_tasks": orch_status.get('total_tasks', 0),
                        "active_tasks": orch_status.get('active_tasks', 0),
                        "queue_size": orch_status.get('queue_size', 0)
                    },
                    "metrics": metrics
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                time.sleep(user_preferences.get('refresh_interval', 2))
            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                time.sleep(5)
    
    return Response(generate(), mimetype='text/event-stream')


@app.route('/api/benchmark', methods=['POST'])
def run_benchmark():
    """运行性能测试"""
    try:
        data = request.json
        num_tasks = data.get('num_tasks', 10)
        
        components = init_components()
        
        task_ids = []
        start_time = time.time()
        
        for i in range(num_tasks):
            def benchmark_task(idx):
                time.sleep(0.1)
                return idx * 2
            
            task_id = orchestrator.submit(
                benchmark_task, i,
                name=f"benchmark_task_{i}",
                priority=TaskPriority.MEDIUM
            )
            task_ids.append(task_id)
        
        add_event("benchmark_started", {"num_tasks": num_tasks})
        
        return jsonify({
            "success": True,
            "data": {
                "task_ids": task_ids,
                "num_tasks": num_tasks,
                "start_time": start_time
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/resources', methods=['GET'])
def get_resources():
    """获取系统资源使用情况"""
    try:
        import psutil
        
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        resources = {
            "cpu": {
                "percent": cpu_percent,
                "count": psutil.cpu_count()
            },
            "memory": {
                "total": memory.total,
                "used": memory.used,
                "percent": memory.percent,
                "available": memory.available
            },
            "disk": {
                "total": disk.total,
                "used": disk.used,
                "percent": disk.percent
            }
        }
        
        return jsonify({
            "success": True,
            "data": resources
        })
    except ImportError:
        return jsonify({
            "success": True,
            "data": {
                "cpu": {"percent": 0, "count": 0},
                "memory": {"total": 0, "used": 0, "percent": 0, "available": 0},
                "disk": {"total": 0, "used": 0, "percent": 0}
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/help', methods=['GET'])
def get_help():
    """获取帮助文档"""
    help_docs = {
        "overview": {
            "title": "PROME 系统概述",
            "content": "燧者（Prome）是一个具备自主进化能力的智能体架构，通过三大核心基础模块和三层进化闭环，实现智能体的持续学习和自我提升。"
        },
        "modules": {
            "memory": {
                "title": "记忆与知识中枢",
                "description": "包含短期工作记忆、向量数据库和知识图谱"
            },
            "skills": {
                "title": "动作技能库",
                "description": "支持动态注册和执行技能，以及从经验中蒸馏新技能"
            },
            "sandbox": {
                "title": "数字孪生沙盒",
                "description": "与真实世界物理规律一致的虚拟环境，用于无损高频试错"
            },
            "loops": {
                "title": "三环进化闭环",
                "description": "Inner Loop（秒级响应）、Middle Loop（分钟级反思）、Outer Loop（小时/天级跃迁）"
            }
        },
        "shortcuts": [
            {"key": "Ctrl+S", "action": "保存设置"},
            {"key": "Ctrl+R", "action": "刷新数据"},
            {"key": "Esc", "action": "关闭模态框"}
        ]
    }
    
    return jsonify({
        "success": True,
        "data": help_docs
    })


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    init_components()
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
