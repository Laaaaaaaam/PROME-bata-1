import ast
import pytest
from pathlib import Path


class TestIsolation:
    def test_actor_no_graph_import(self):
        actor_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "actor.py"
        with open(actor_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)

        forbidden_names = {"WorldStateGraph", "GraphManager", "StateNode", "ActionEdge"}
        found_names = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                found_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name):
                    found_names.add(node.value.id)

        violations = found_names & forbidden_names
        assert not violations, f"Actor imports forbidden names: {violations}"

    def test_actor_no_world_state_import(self):
        actor_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "actor.py"
        with open(actor_path, "r", encoding="utf-8") as f:
            source = f.read()

        assert "world_state" not in source, "Actor should not import from world_state"
        assert "from prome.world_state" not in source, "Actor should not import from world_state"

    def test_planner_no_llm_import(self):
        planner_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "planner.py"
        with open(planner_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)

        forbidden_names = {"LLMProvider", "LLMClient", "llm"}
        found_names = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                found_names.add(node.id)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    found_names.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    found_names.add(node.module)

        violations = found_names & forbidden_names
        assert not violations, f"Planner should not reference LLM: {violations}"

    def test_archivist_no_graph_import(self):
        archivist_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "archivist.py"
        with open(archivist_path, "r", encoding="utf-8") as f:
            source = f.read()

        assert "world_state" not in source, "Archivist should not import from world_state"
        assert "GraphManager" not in source, "Archivist should not import GraphManager"

    def test_no_cross_brain_imports(self):
        brains_dir = Path(__file__).parent.parent.parent / "src" / "prome" / "brains"

        for brain_file in ["archivist.py", "planner.py", "actor.py"]:
            file_path = brains_dir / brain_file
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()

            if brain_file == "archivist.py":
                assert "from .planner" not in source, "Archivist should not import Planner"
                assert "from .actor" not in source, "Archivist should not import Actor"
            elif brain_file == "planner.py":
                assert "from .archivist" not in source, "Planner should not import Archivist"
                assert "from .actor" not in source, "Planner should not import Actor"
            elif brain_file == "actor.py":
                assert "from .archivist" not in source, "Actor should not import Archivist"
                assert "from .planner" not in source, "Actor should not import Planner"

    def test_archivist_temperature_zero(self):
        archivist_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "archivist.py"
        with open(archivist_path, "r", encoding="utf-8") as f:
            source = f.read()

        assert "temperature=0.0" in source, "Archivist must use temperature=0.0"

    def test_no_sync_sleep(self):
        brains_dir = Path(__file__).parent.parent.parent / "src" / "prome" / "brains"

        for brain_file in ["archivist.py", "planner.py", "actor.py"]:
            file_path = brains_dir / brain_file
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()

            if brain_file == "actor.py":
                assert "time.sleep" not in source, f"{brain_file} should use asyncio.sleep, not time.sleep"
                assert "asyncio.sleep" in source, f"{brain_file} should use asyncio.sleep"

    def test_has_timeout(self):
        archivist_path = Path(__file__).parent.parent.parent / "src" / "prome" / "brains" / "archivist.py"
        with open(archivist_path, "r", encoding="utf-8") as f:
            source = f.read()

        assert "asyncio.wait_for" in source, "Archivist must have timeout for LLM calls"
        assert "timeout=" in source, "Archivist must have timeout parameter"
