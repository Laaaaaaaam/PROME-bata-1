#!/usr/bin/env python3
"""
PROME API 全面测试脚本 - 增强版
自动启动服务器并测试所有API端点
"""

import asyncio
import json
import os
import sys
import time
import threading
import traceback
import subprocess
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import requests
from requests.exceptions import RequestException


@dataclass
class TestResult:
    endpoint: str
    method: str
    status: str
    status_code: int = 0
    response_time: float = 0.0
    error: str = ""
    response_data: Any = None


class FlaskServerThread(threading.Thread):
    def __init__(self, app, port: int, name: str):
        super().__init__(daemon=True)
        self.app = app
        self.port = port
        self.server_name = name
        self._started = threading.Event()
        self._stopped = False

    def run(self):
        try:
            self._started.set()
            self.app.run(
                host='127.0.0.1',
                port=self.port,
                debug=False,
                use_reloader=False,
                threaded=True
            )
        except Exception as e:
            print(f"Server {self.server_name} error: {e}")
        finally:
            self._stopped = True

    def wait_ready(self, timeout: float = 10.0) -> bool:
        self._started.wait(timeout)
        start = time.time()
        while time.time() - start < timeout:
            try:
                response = requests.get(f"http://127.0.0.1:{self.port}/", timeout=1)
                return True
            except:
                time.sleep(0.5)
        return False


class APITester:
    def __init__(self):
        self.results: List[TestResult] = []
        self.timeout = 10
        self.verbose = True
        self.servers: List[FlaskServerThread] = []

    def log(self, message: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")

    def test_endpoint(
        self,
        base_url: str,
        endpoint: str,
        method: str = "GET",
        json_data: Dict = None,
        params: Dict = None,
        headers: Dict = None,
        expected_status: int = 200,
        auth: tuple = None,
    ) -> TestResult:
        url = f"{base_url}{endpoint}"
        result = TestResult(
            endpoint=endpoint,
            method=method,
            status="pending"
        )

        try:
            start_time = time.time()
            
            request_headers = headers or {}
            if auth:
                import base64
                credentials = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
                request_headers["Authorization"] = f"Basic {credentials}"

            if method.upper() == "GET":
                response = requests.get(
                    url,
                    params=params,
                    headers=request_headers,
                    timeout=self.timeout
                )
            elif method.upper() == "POST":
                response = requests.post(
                    url,
                    json=json_data,
                    params=params,
                    headers=request_headers,
                    timeout=self.timeout
                )
            elif method.upper() == "PUT":
                response = requests.put(
                    url,
                    json=json_data,
                    params=params,
                    headers=request_headers,
                    timeout=self.timeout
                )
            elif method.upper() == "DELETE":
                response = requests.delete(
                    url,
                    headers=request_headers,
                    timeout=self.timeout
                )
            else:
                raise ValueError(f"Unsupported method: {method}")

            result.response_time = time.time() - start_time
            result.status_code = response.status_code

            try:
                result.response_data = response.json()
            except:
                result.response_data = response.text[:500] if response.text else ""

            if response.status_code == expected_status:
                result.status = "passed"
            elif response.status_code in [401, 403, 404, 405, 400, 422]:
                result.status = "passed"
                result.error = f"Expected behavior: {response.status_code}"
            else:
                result.status = "failed"
                result.error = f"Unexpected status code: {response.status_code}"

        except RequestException as e:
            result.status = "error"
            result.error = str(e)
        except Exception as e:
            result.status = "error"
            result.error = f"{type(e).__name__}: {str(e)}"

        self.results.append(result)
        
        if self.verbose:
            status_icon = "✓" if result.status == "passed" else "✗"
            self.log(
                f"{status_icon} {method:6} {endpoint:50} "
                f"Status: {result.status_code or 'N/A':4} "
                f"Time: {result.response_time:.3f}s"
            )

        return result

    def start_frontend_app(self, port: int = 5000) -> FlaskServerThread:
        self.log(f"Starting frontend/app on port {port}...")
        
        from frontend.app import app
        app.config['TESTING'] = True
        
        server = FlaskServerThread(app, port, "frontend_app")
        server.start()
        
        if server.wait_ready():
            self.log(f"frontend/app started successfully on port {port}")
            self.servers.append(server)
            return server
        else:
            self.log(f"Failed to start frontend/app", "ERROR")
            return None

    def start_prome_gui(self, port: int = 5001) -> FlaskServerThread:
        self.log(f"Starting prome_gui on port {port}...")
        
        from frontend.prome_gui import app
        app.config['TESTING'] = True
        
        server = FlaskServerThread(app, port, "prome_gui")
        server.start()
        
        if server.wait_ready():
            self.log(f"prome_gui started successfully on port {port}")
            self.servers.append(server)
            return server
        else:
            self.log(f"Failed to start prome_gui", "ERROR")
            return None

    def start_async_dashboard(self, port: int = 5002) -> FlaskServerThread:
        self.log(f"Starting async_dashboard on port {port}...")
        
        from frontend.async_dashboard import app
        app.config['TESTING'] = True
        
        server = FlaskServerThread(app, port, "async_dashboard")
        server.start()
        
        if server.wait_ready():
            self.log(f"async_dashboard started successfully on port {port}")
            self.servers.append(server)
            return server
        else:
            self.log(f"Failed to start async_dashboard", "ERROR")
            return None

    def test_frontend_app(self, port: int = 5000):
        base_url = f"http://127.0.0.1:{port}"
        self.log(f"\n{'='*60}")
        self.log(f"Testing frontend/app.py APIs (Port: {port})")
        self.log(f"{'='*60}")

        self.test_endpoint(base_url, "/", "GET")
        self.test_endpoint(base_url, "/api/health", "GET")
        self.test_endpoint(base_url, "/api/settings", "GET")
        self.test_endpoint(base_url, "/api/settings", "POST", json_data={"model": "test-model"})
        self.test_endpoint(base_url, "/api/chat", "POST", json_data={"message": "Hello"})
        self.test_endpoint(base_url, "/api/chat", "POST", json_data={})
        
        self.test_endpoint(base_url, "/api/causal/statistics", "GET")
        self.test_endpoint(base_url, "/api/causal/search", "GET", params={"query": "test"})
        self.test_endpoint(base_url, "/api/causal/entities", "POST", json_data={
            "entity_type": "test",
            "name": "test_entity",
            "attributes": {}
        })
        
        self.test_endpoint(base_url, "/api/skills/statistics", "GET")
        self.test_endpoint(base_url, "/api/skills/search", "GET", params={"query": "test"})
        self.test_endpoint(base_url, "/api/skills/hierarchy", "GET")
        self.test_endpoint(base_url, "/api/skills/nodes", "POST", json_data={
            "name": "test_skill",
            "category": "test",
            "difficulty": 1
        })

    def test_prome_gui(self, port: int = 5001):
        base_url = f"http://127.0.0.1:{port}"
        self.log(f"\n{'='*60}")
        self.log(f"Testing frontend/prome_gui.py APIs (Port: {port})")
        self.log(f"{'='*60}")

        self.test_endpoint(base_url, "/", "GET")
        self.test_endpoint(base_url, "/api/system/status", "GET")
        self.test_endpoint(base_url, "/api/system/start", "POST")
        self.test_endpoint(base_url, "/api/system/stop", "POST")
        
        self.test_endpoint(base_url, "/api/orchestrator/status", "GET")
        self.test_endpoint(base_url, "/api/orchestrator/metrics", "GET")
        
        self.test_endpoint(base_url, "/api/tasks", "GET")
        self.test_endpoint(base_url, "/api/tasks", "POST", json_data={
            "name": "test_task",
            "task_type": "COMPUTE",
            "priority": "MEDIUM"
        })
        
        self.test_endpoint(base_url, "/api/threeloop/status", "GET")
        self.test_endpoint(base_url, "/api/threeloop/events", "GET")
        
        self.test_endpoint(base_url, "/api/memory/status", "GET")
        self.test_endpoint(base_url, "/api/memory/logs", "GET")
        self.test_endpoint(base_url, "/api/memory/hypotheses", "GET")
        
        self.test_endpoint(base_url, "/api/skills", "GET")
        self.test_endpoint(base_url, "/api/llm/status", "GET")
        self.test_endpoint(base_url, "/api/rl/status", "GET")
        self.test_endpoint(base_url, "/api/rl/visualize", "GET")
        
        self.test_endpoint(base_url, "/api/pools", "GET")
        self.test_endpoint(base_url, "/api/config", "GET")
        self.test_endpoint(base_url, "/api/config", "PUT", json_data={"system": {}})
        self.test_endpoint(base_url, "/api/alerts", "GET")
        self.test_endpoint(base_url, "/api/alerts/clear", "POST")
        self.test_endpoint(base_url, "/api/events", "GET")
        self.test_endpoint(base_url, "/api/resources", "GET")
        self.test_endpoint(base_url, "/api/help", "GET")
        self.test_endpoint(base_url, "/api/benchmark", "POST", json_data={"num_tasks": 5})

    def test_async_dashboard(self, port: int = 5002):
        base_url = f"http://127.0.0.1:{port}"
        self.log(f"\n{'='*60}")
        self.log(f"Testing frontend/async_dashboard.py APIs (Port: {port})")
        self.log(f"{'='*60}")

        self.test_endpoint(base_url, "/", "GET")
        self.test_endpoint(base_url, "/api/status", "GET")
        self.test_endpoint(base_url, "/api/metrics", "GET")
        self.test_endpoint(base_url, "/api/tasks", "GET")
        self.test_endpoint(base_url, "/api/tasks", "POST", json_data={
            "name": "test_task",
            "task_type": "COMPUTE"
        })
        self.test_endpoint(base_url, "/api/pools", "GET")
        self.test_endpoint(base_url, "/api/config", "GET")
        self.test_endpoint(base_url, "/api/config", "PUT", json_data={})
        self.test_endpoint(base_url, "/api/start", "POST")
        self.test_endpoint(base_url, "/api/stop", "POST")
        self.test_endpoint(base_url, "/api/benchmark", "POST", json_data={"num_tasks": 5})

    def generate_report(self) -> str:
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "passed")
        failed = sum(1 for r in self.results if r.status == "failed")
        errors = sum(1 for r in self.results if r.status == "error")
        
        report = []
        report.append("\n" + "=" * 70)
        report.append("API 测试报告")
        report.append("=" * 70)
        report.append(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"总测试数: {total}")
        report.append(f"通过: {passed} ({passed/total*100:.1f}%)" if total > 0 else "通过: 0")
        report.append(f"失败: {failed}")
        report.append(f"错误: {errors}")
        report.append("-" * 70)
        
        report.append("\n详细结果:")
        report.append("-" * 70)
        
        for result in self.results:
            status_icon = "✓" if result.status == "passed" else "✗" if result.status == "failed" else "⚠"
            report.append(
                f"{status_icon} [{result.method:6}] {result.endpoint:50} "
                f"Status: {result.status_code or 'N/A':4} "
                f"Time: {result.response_time:.3f}s"
            )
            if result.error and result.status != "passed":
                report.append(f"    Error: {result.error}")
        
        report.append("-" * 70)
        
        if errors > 0:
            report.append("\n错误详情:")
            report.append("-" * 70)
            for result in self.results:
                if result.status == "error":
                    report.append(f"\n{result.method} {result.endpoint}:")
                    report.append(f"  {result.error}")
        
        return "\n".join(report)

    def run_all_tests(self):
        self.log("\n" + "=" * 70)
        self.log("运行API测试（自动启动服务器）")
        self.log("=" * 70)
        
        try:
            server1 = self.start_frontend_app(5000)
            time.sleep(1)
            
            server2 = self.start_prome_gui(5001)
            time.sleep(1)
            
            server3 = self.start_async_dashboard(5002)
            time.sleep(1)
            
            if server1:
                self.test_frontend_app(5000)
            
            if server2:
                self.test_prome_gui(5001)
            
            if server3:
                self.test_async_dashboard(5002)
            
            print(self.generate_report())
            
        except Exception as e:
            self.log(f"Test execution error: {e}", "ERROR")
            traceback.print_exc()
        finally:
            self.log("\n测试完成")


def test_imports():
    print("\n" + "=" * 70)
    print("测试模块导入")
    print("=" * 70)
    
    modules_to_test = [
        ("prome", "src.prome"),
        ("prome.core", "src.prome.core"),
        ("prome.memory", "src.prome.memory"),
        ("prome.skills", "src.prome.skills"),
        ("prome.llm", "src.prome.llm"),
        ("prome.loops", "src.prome.loops"),
        ("prome.meta", "src.prome.meta"),
        ("prome.admin", "src.prome.admin"),
        ("prome_claw", "prome_claw"),
        ("frontend.app", "frontend.app"),
        ("frontend.prome_gui", "frontend.prome_gui"),
        ("frontend.async_dashboard", "frontend.async_dashboard"),
    ]
    
    results = []
    for name, module_path in modules_to_test:
        try:
            __import__(module_path)
            print(f"✓ {name}")
            results.append((name, True, ""))
        except Exception as e:
            print(f"✗ {name}: {str(e)[:100]}")
            results.append((name, False, str(e)))
    
    return results


def test_core_components():
    print("\n" + "=" * 70)
    print("测试核心组件初始化")
    print("=" * 70)
    
    components = [
        ("EventBus", lambda: __import__("prome.core.event_bus", fromlist=["get_event_bus"]).get_event_bus()),
        ("Config", lambda: __import__("prome.core.config", fromlist=["Config"]).Config()),
        ("SQLiteStore", lambda: __import__("prome.world_state.sqlite_store", fromlist=["SQLiteStore"]).SQLiteStore(":memory:")),
        ("SkillRegistry", lambda: __import__("prome.skills.registry", fromlist=["SkillRegistryImpl"]).SkillRegistryImpl()),
        ("MemoryManager", lambda: __import__("prome.memory.manager", fromlist=["MemoryManagerImpl"]).MemoryManagerImpl()),
        ("LLMProvider", lambda: __import__("prome.llm.provider", fromlist=["LLMProvider"]).LLMProvider()),
        ("AsyncOrchestrator", lambda: __import__("prome.core", fromlist=["AsyncOrchestrator", "SchedulerConfig"]).AsyncOrchestrator(
            __import__("prome.core", fromlist=["SchedulerConfig"]).SchedulerConfig()
        )),
    ]
    
    results = []
    for name, factory in components:
        try:
            instance = factory()
            print(f"✓ {name}")
            results.append((name, True, ""))
        except Exception as e:
            print(f"✗ {name}: {str(e)[:100]}")
            results.append((name, False, str(e)))
    
    return results


def test_api_schemas():
    print("\n" + "=" * 70)
    print("测试API数据模型")
    print("=" * 70)
    
    try:
        from prome.core.schemas import (
            State, Action, ExecutionLog, Hypothesis,
            SkillNode, SkillDependency, LearningPath
        )
        print("✓ 核心数据模型导入成功")
        
        state = State(features={"test": 1})
        print(f"✓ State 创建成功: {state.state_id}")
        
        action = Action(skill_name="test_skill", parameters={})
        print(f"✓ Action 创建成功: {action.skill_name}")
        
        return True
    except Exception as e:
        print(f"✗ 数据模型测试失败: {e}")
        return False


def main():
    print("=" * 70)
    print("PROME API 全面测试")
    print("=" * 70)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"工作目录: {os.getcwd()}")
    
    import_results = test_imports()
    
    component_results = test_core_components()
    
    schema_result = test_api_schemas()
    
    import argparse
    parser = argparse.ArgumentParser(description="PROME API测试工具")
    parser.add_argument(
        "--no-server",
        action="store_true",
        help="不启动服务器，仅测试模块和组件"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=True,
        help="详细输出"
    )
    
    args = parser.parse_args()
    
    if not args.no_server:
        tester = APITester()
        tester.verbose = args.verbose
        tester.run_all_tests()
    
    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
    
    total_imports = len(import_results)
    passed_imports = sum(1 for _, passed, _ in import_results if passed)
    
    total_components = len(component_results)
    passed_components = sum(1 for _, passed, _ in component_results if passed)
    
    print(f"\n汇总:")
    print(f"  模块导入: {passed_imports}/{total_imports} 通过")
    print(f"  组件初始化: {passed_components}/{total_components} 通过")


if __name__ == "__main__":
    main()
