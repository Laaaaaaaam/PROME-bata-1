"""
异步任务调度系统Web GUI后端API
提供RESTful接口供前端调用
"""
from flask import Flask, render_template, jsonify, request, Response
from flask_cors import CORS
import json
import time
from datetime import datetime
from typing import Dict, Any, List
import logging

from prome.core import (
    AsyncOrchestrator,
    SchedulerConfig,
    PoolConfig,
    TaskPriority,
    TaskType,
    RetryPolicy,
    get_orchestrator
)

logger = logging.getLogger(__name__)

app = Flask(__name__,
            template_folder='../frontend/templates',
            static_folder='../frontend/static')

app.jinja_env.variable_start_string = '[['
app.jinja_env.variable_end_string = ']]'

CORS(app)

orchestrator = None
config_store = {
    "max_concurrent_tasks": 10,
    "enable_priority_queue": True,
    "enable_dependency_resolution": True,
    "enable_auto_retry": True,
    "default_timeout": 300.0
}


def init_orchestrator():
    """初始化编排器"""
    global orchestrator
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
        logger.info("编排器已初始化并启动")
    return orchestrator


@app.route('/')
def index():
    """主页"""
    return render_template('dashboard.html')


@app.route('/api/status', methods=['GET'])
def get_status():
    """获取系统状态"""
    try:
        orch = init_orchestrator()
        status = orch.get_status()
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """获取性能指标"""
    try:
        orch = init_orchestrator()
        metrics = orch.get_performance_metrics()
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
        orch = init_orchestrator()
        status = orch.get_status()
        
        tasks = []
        for task_id, task in orch._tasks.items():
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
        orch = init_orchestrator()
        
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
        
        task_id = orch.submit(
            sample_task,
            name=data.get('name', 'sample_task'),
            priority=priority,
            task_type=task_type,
            timeout=timeout,
            retry_policy=retry_policy,
            dependencies=dependencies
        )
        
        return jsonify({
            "success": True,
            "data": {
                "task_id": task_id
            }
        })
    except Exception as e:
        logger.error(f"提交任务失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    try:
        orch = init_orchestrator()
        task = orch.get_task(task_id)
        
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
        
        result = orch.get_result(task_id, timeout=0.1)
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
        orch = init_orchestrator()
        success = orch.cancel(task_id)
        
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


@app.route('/api/pools', methods=['GET'])
def get_pools():
    """获取资源池状态"""
    try:
        orch = init_orchestrator()
        status = orch.get_status()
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
        "data": config_store
    })


@app.route('/api/config', methods=['PUT'])
def update_config():
    """更新配置"""
    try:
        global orchestrator
        data = request.json
        
        for key in ['max_concurrent_tasks', 'enable_priority_queue', 
                    'enable_dependency_resolution', 'enable_auto_retry', 'default_timeout']:
            if key in data:
                config_store[key] = data[key]
        
        if orchestrator:
            orchestrator.stop()
            orchestrator = None
        
        return jsonify({
            "success": True,
            "data": config_store
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/stream')
def stream():
    """SSE流式更新"""
    def generate():
        orch = init_orchestrator()
        while True:
            try:
                status = orch.get_status()
                metrics = orch.get_performance_metrics()
                
                data = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "status": {
                        "total_tasks": status.get('total_tasks', 0),
                        "active_tasks": status.get('active_tasks', 0),
                        "queue_size": status.get('queue_size', 0)
                    },
                    "metrics": metrics
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                time.sleep(1)
            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                time.sleep(5)
    
    return Response(generate(), mimetype='text/event-stream')


@app.route('/api/start', methods=['POST'])
def start_orchestrator():
    """启动编排器"""
    try:
        orch = init_orchestrator()
        return jsonify({
            "success": True,
            "message": "Orchestrator started"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/stop', methods=['POST'])
def stop_orchestrator():
    """停止编排器"""
    try:
        global orchestrator
        if orchestrator:
            orchestrator.stop()
            orchestrator = None
        
        return jsonify({
            "success": True,
            "message": "Orchestrator stopped"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/benchmark', methods=['POST'])
def run_benchmark():
    """运行性能测试"""
    try:
        data = request.json
        num_tasks = data.get('num_tasks', 10)
        
        orch = init_orchestrator()
        
        task_ids = []
        start_time = time.time()
        
        for i in range(num_tasks):
            def benchmark_task(idx):
                time.sleep(0.1)
                return idx * 2
            
            task_id = orch.submit(
                benchmark_task, i,
                name=f"benchmark_task_{i}",
                priority=TaskPriority.MEDIUM
            )
            task_ids.append(task_id)
        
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


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
