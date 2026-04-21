"""
MVP-0: 导入与初始化验证
测试目标: 确认系统能正常导入和初始化核心组件
"""
import sys
import os
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

passed = []
failed = []

def check(name, fn):
    try:
        fn()
        passed.append(name)
        print(f"[PASS] {name}")
    except Exception as e:
        failed.append((name, str(e)))
        print(f"[FAIL] {name}: {e}")

# 1. import prome
check("import prome", lambda: __import__('prome'))

# 2. Settings
def _check_settings():
    from prome.core.config import settings
    assert settings.llm_model, "llm_model is empty"
    assert settings.ollama_base_url, "ollama_base_url is empty"
check("Settings 加载", _check_settings)

# 3. SQLiteStore
def _check_sqlite():
    from prome.world_state import SQLiteStore
    db_path = os.path.join(tempfile.gettempdir(), "mvp0_test.db")
    store = SQLiteStore(db_path)
    # cleanup
    if os.path.exists(db_path):
        os.remove(db_path)
check("SQLiteStore 实例化", _check_sqlite)

# 4. GraphManager
def _check_graph():
    from prome.world_state import GraphManager, SQLiteStore
    db_path = os.path.join(tempfile.gettempdir(), "mvp0_graph.db")
    store = SQLiteStore(db_path)
    gm = GraphManager(store)
    if os.path.exists(db_path):
        os.remove(db_path)
check("GraphManager 实例化", _check_graph)

# 5. Planner
def _check_planner():
    from prome.world_state import SQLiteStore
    from prome.brains.planner import Planner
    db_path = os.path.join(tempfile.gettempdir(), "mvp0_planner.db")
    store = SQLiteStore(db_path)
    p = Planner(store)
    if os.path.exists(db_path):
        os.remove(db_path)
check("Planner 实例化", _check_planner)

# 6. Actor
def _check_actor():
    import pyautogui
    from prome.brains.actor import Actor
    a = Actor(mouse=pyautogui)
check("Actor 实例化", _check_actor)

# 7. Archivist
def _check_archivist():
    from prome.brains.archivist import Archivist
    from prome.world_state import SQLiteStore
    db_path = os.path.join(tempfile.gettempdir(), "mvp0_archivist.db")
    store = SQLiteStore(db_path)
    # Create a mock LLM
    class MockLLM:
        async def chat(self, *a, **kw):
            return {"content": "test"}
    a = Archivist(store=store, llm=MockLLM())
    if os.path.exists(db_path):
        os.remove(db_path)
check("Archivist 实例化", _check_archivist)

# 8. PerceptionPipeline
def _check_perception():
    from prome.perception import PerceptionPipeline
    p = PerceptionPipeline()
check("PerceptionPipeline 实例化", _check_perception)

# 9. SkillRegistry
def _check_skills():
    from prome.skills import SkillRegistryImpl
    s = SkillRegistryImpl()
check("SkillRegistry 实例化", _check_skills)

# 10. Ollama connectivity
def _check_ollama():
    import urllib.request
    resp = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5)
    assert resp.status == 200
    import json
    data = json.loads(resp.read())
    models = [m["name"] for m in data.get("models", [])]
    assert "qwen3.5:4b" in models, f"qwen3.5:4b not found. Available: {models}"
check("Ollama 连接 + qwen3.5:4b 可用", _check_ollama)

print(f"\n{'='*50}")
print(f"MVP-0 结果: {len(passed)} 通过, {len(failed)} 失败")
if failed:
    for name, err in failed:
        print(f"  FAIL: {name} -> {err}")
else:
    print("所有检查通过！")
sys.exit(0 if not failed else 1)
