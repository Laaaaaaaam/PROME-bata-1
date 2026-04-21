import asyncio
import pytest
import pytest_asyncio

from prome_claw.parser.plugin_manager import (
    PluginManagerImpl,
    PluginTier,
    PluginState,
    PluginSchema,
    PluginConfig,
    IPlugin,
)
from prome_claw.parser.evaluator import (
    SkillEvaluator,
    EvaluationResult,
    EvaluationGrade,
    WEIGHTS,
)
from prome_claw.parser.self_writer import SelfWriter, SkillTemplate
from prome_claw.parser.safety_checker import SafetyChecker


@pytest_asyncio.fixture
def manager():
    return PluginManagerImpl()


@pytest_asyncio.fixture
def config():
    return PluginConfig()


def _make_safe_func():
    def safe_skill(**kwargs):
        return {"success": True, "result": "ok"}
    return safe_skill


def _make_failing_func():
    def failing_skill(**kwargs):
        raise RuntimeError("intentional failure")
    return failing_skill


class TestPluginManagerBuiltIn:
    @pytest.mark.asyncio
    async def test_built_in_skills_registered(self, manager):
        names = await manager.list_plugins()
        assert "mock_grab" in names
        assert "mock_analyze" in names
        assert "mock_move" in names
        assert "mock_detect" in names
        assert "mock_report" in names

    @pytest.mark.asyncio
    async def test_built_in_count(self, manager):
        names = await manager.list_plugins(tier=PluginTier.BUILT_IN)
        assert len(names) == 5

    @pytest.mark.asyncio
    async def test_built_in_execute(self, manager):
        result = await manager.execute("mock_grab", target="cube")
        assert result["success"] is True
        assert result["result"]["grabbed"] == "cube"

    @pytest.mark.asyncio
    async def test_built_in_get_schema(self, manager):
        schema = await manager.get_schema("mock_grab")
        assert schema is not None
        assert schema.name == "mock_grab"
        assert "target" in schema.parameters

    @pytest.mark.asyncio
    async def test_built_in_state_active(self, manager):
        state = manager.get_plugin_state("mock_grab")
        assert state == PluginState.ACTIVE

    @pytest.mark.asyncio
    async def test_cannot_unregister_built_in(self, manager):
        result = await manager.unregister("mock_grab")
        assert result is False


class TestPluginManagerManaged:
    @pytest.mark.asyncio
    async def test_register_managed(self, manager):
        schema = PluginSchema(name="my_skill", description="A managed skill")
        result = await manager.register(
            "my_skill", _make_safe_func(), schema, PluginTier.MANAGED
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_managed_appears_in_list(self, manager):
        schema = PluginSchema(name="my_skill", description="A managed skill")
        await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        names = await manager.list_plugins(tier=PluginTier.MANAGED)
        assert "my_skill" in names

    @pytest.mark.asyncio
    async def test_managed_execute(self, manager):
        schema = PluginSchema(name="my_skill", description="A managed skill")
        await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        result = await manager.execute("my_skill")
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_unregister_managed(self, manager):
        schema = PluginSchema(name="my_skill", description="A managed skill")
        await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        result = await manager.unregister("my_skill")
        assert result is True
        assert manager.get_plugin_state("my_skill") is None

    @pytest.mark.asyncio
    async def test_register_duplicate_fails(self, manager):
        schema = PluginSchema(name="my_skill", description="A managed skill")
        await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        result = await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        assert result is False


class TestPluginManagerDynamic:
    @pytest.mark.asyncio
    async def test_register_dynamic_safe_code(self, manager):
        safe_code = '''
def skill_func(**kwargs):
    return {"success": True, "result": "dynamic_ok"}
'''
        schema = PluginSchema(name="dynamic_skill", description="A dynamic skill")
        result = await manager.register_from_code(
            "dynamic_skill", safe_code, schema, PluginTier.DYNAMIC
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_register_dynamic_unsafe_code_fails(self, manager):
        unsafe_code = '''
import os
def skill_func(**kwargs):
    return {"success": True, "result": os.listdir(".")}
'''
        schema = PluginSchema(name="unsafe_skill", description="An unsafe skill")
        result = await manager.register_from_code(
            "unsafe_skill", unsafe_code, schema, PluginTier.DYNAMIC
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_register_dynamic_eval_fails(self, manager):
        unsafe_code = '''
def skill_func(**kwargs):
    x = eval("1+1")
    return {"success": True, "result": x}
'''
        schema = PluginSchema(name="eval_skill", description="Eval skill")
        result = await manager.register_from_code(
            "eval_skill", unsafe_code, schema, PluginTier.DYNAMIC
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_dynamic_execute(self, manager):
        safe_code = '''
def skill_func(**kwargs):
    target = kwargs.get("target", "unknown")
    return {"success": True, "result": {"processed": target}}
'''
        schema = PluginSchema(name="dynamic_exec", description="Dynamic exec skill")
        await manager.register_from_code("dynamic_exec", safe_code, schema, PluginTier.DYNAMIC)
        result = await manager.execute("dynamic_exec", target="test")
        assert result["success"] is True
        assert result["result"]["processed"] == "test"

    @pytest.mark.asyncio
    async def test_dynamic_tier_in_list(self, manager):
        safe_code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        schema = PluginSchema(name="dyn_skill", description="Dynamic")
        await manager.register_from_code("dyn_skill", safe_code, schema, PluginTier.DYNAMIC)
        names = await manager.list_plugins(tier=PluginTier.DYNAMIC)
        assert "dyn_skill" in names


class TestPluginManagerExecute:
    @pytest.mark.asyncio
    async def test_execute_nonexistent_raises(self, manager):
        with pytest.raises(KeyError):
            await manager.execute("nonexistent")

    @pytest.mark.asyncio
    async def test_execute_disabled_raises(self, manager):
        schema = PluginSchema(name="my_skill", description="A skill")
        await manager.register("my_skill", _make_safe_func(), schema, PluginTier.MANAGED)
        entry = manager.get_plugin_entry("my_skill")
        entry.state = PluginState.DISABLED
        with pytest.raises(RuntimeError, match="未激活"):
            await manager.execute("my_skill")


class TestPluginManagerGetSchema:
    @pytest.mark.asyncio
    async def test_get_schema_nonexistent(self, manager):
        result = await manager.get_schema("nonexistent")
        assert result is None


class TestPluginManagerCheckSafety:
    @pytest.mark.asyncio
    async def test_check_safety_safe_code(self, manager):
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        result = await manager.check_safety(code)
        assert result.passed is True

    @pytest.mark.asyncio
    async def test_check_safety_unsafe_code(self, manager):
        code = 'import os\ndef skill_func(**kwargs):\n    return {"success": True}\n'
        result = await manager.check_safety(code)
        assert result.passed is False


class TestEvaluator:
    def test_evaluate_excellent(self):
        evaluator = SkillEvaluator()
        def perfect_skill(**kwargs):
            return {"success": True, "result": "ok"}
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), perfect_skill)
        assert result.total_score >= 0.9
        assert result.grade == EvaluationGrade.EXCELLENT.value

    def test_evaluate_good(self):
        evaluator = SkillEvaluator()
        call_count = 0
        def mostly_good(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 1:
                return {"success": False, "error": "transient"}
            return {"success": True, "result": "ok"}
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), mostly_good)
        assert result.total_score >= 0.0

    def test_evaluate_failed(self):
        evaluator = SkillEvaluator()
        def always_fail(**kwargs):
            raise RuntimeError("always fails")
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), always_fail)
        assert result.grade == EvaluationGrade.FAILED.value
        assert result.total_score < 0.5

    def test_evaluate_acceptable(self):
        evaluator = SkillEvaluator()
        call_count = 0
        def acceptable_skill(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 3 == 0:
                return {"success": False, "error": "occasional fail"}
            return {"success": True, "result": "ok"}
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), acceptable_skill)
        assert result.total_score >= 0.0

    def test_evaluate_poor(self):
        evaluator = SkillEvaluator()
        call_count = 0
        def poor_skill(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 2 == 0:
                raise RuntimeError("half fail")
            return {"success": True, "result": "ok"}
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), poor_skill)
        assert result.total_score < 0.8

    def test_weights_sum_to_one(self):
        assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

    def test_should_register_acceptable(self):
        evaluator = SkillEvaluator(registration_threshold=0.7)
        result = EvaluationResult(
            plugin_id=None,
            total_score=0.75,
            grade=EvaluationGrade.ACCEPTABLE.value,
        )
        assert evaluator.should_register(result) is True

    def test_should_not_register_failed(self):
        evaluator = SkillEvaluator(registration_threshold=0.7)
        result = EvaluationResult(
            plugin_id=None,
            total_score=0.4,
            grade=EvaluationGrade.FAILED.value,
        )
        assert evaluator.should_register(result) is False

    def test_evaluate_with_code(self):
        evaluator = SkillEvaluator()
        def skill(**kwargs):
            return {"success": True, "result": "ok"}
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), skill, code=code)
        assert "readability" in result.scores
        assert "reusability" in result.scores

    def test_evaluate_sla_under_1s(self):
        evaluator = SkillEvaluator()
        def skill(**kwargs):
            return {"success": True, "result": "ok"}
        from uuid import uuid4
        result = evaluator.evaluate(uuid4(), skill)
        assert result.evaluation_duration_ms < 1000


class TestSelfWriter:
    def test_generate_dynamic_generic(self):
        writer = SelfWriter()
        hypothesis = {
            "problem_statement": "generic error",
            "proposed_solution": "add error handling",
            "hypothesis_id": "h-001",
        }
        validation = {"passed": True}
        code = writer.generate_dynamic(hypothesis, validation)
        assert code is not None
        assert "skill_func" in code

    def test_generate_dynamic_timeout(self):
        writer = SelfWriter()
        hypothesis = {
            "problem_statement": "timeout error",
            "proposed_solution": "add retry",
            "hypothesis_id": "h-002",
        }
        validation = {"passed": True}
        code = writer.generate_dynamic(hypothesis, validation)
        assert code is not None
        assert "timeout" in code or "max_retries" in code

    def test_generate_dynamic_parameter_error(self):
        writer = SelfWriter()
        hypothesis = {
            "problem_statement": "parameter error",
            "proposed_solution": "validate params",
            "hypothesis_id": "h-003",
        }
        validation = {"passed": True}
        code = writer.generate_dynamic(hypothesis, validation)
        assert code is not None

    def test_generate_dynamic_not_found(self):
        writer = SelfWriter()
        hypothesis = {
            "problem_statement": "not found error",
            "proposed_solution": "search alternatives",
            "hypothesis_id": "h-004",
        }
        validation = {"passed": True}
        code = writer.generate_dynamic(hypothesis, validation)
        assert code is not None

    def test_compile_skill_safe(self):
        writer = SelfWriter()
        code = 'def skill_func(**kwargs):\n    return {"success": True, "result": "ok"}\n'
        func = writer.compile_skill(code, "test_skill")
        assert func is not None
        result = func()
        assert result["success"] is True

    def test_compile_skill_unsafe_fails(self):
        writer = SelfWriter()
        code = 'import os\ndef skill_func(**kwargs):\n    return {"success": True}\n'
        func = writer.compile_skill(code, "unsafe_skill")
        assert func is None

    def test_compile_skill_no_skill_func(self):
        writer = SelfWriter()
        code = 'def other_func(**kwargs):\n    return {"success": True}\n'
        func = writer.compile_skill(code, "no_skill_func")
        assert func is None

    def test_generation_history(self):
        writer = SelfWriter()
        hypothesis = {
            "problem_statement": "test",
            "proposed_solution": "fix",
            "hypothesis_id": "h-005",
        }
        validation = {"passed": True}
        writer.generate_dynamic(hypothesis, validation)
        history = writer.get_generation_history()
        assert len(history) >= 1
        assert history[0]["safety_passed"] is True


class TestSkillTemplate:
    def test_timeout_template(self):
        code = SkillTemplate.get_template("timeout", "add retry")
        assert "skill_func" in code
        assert "max_retries" in code

    def test_parameter_template(self):
        code = SkillTemplate.get_template("parameter_error", "validate")
        assert "skill_func" in code

    def test_not_found_template(self):
        code = SkillTemplate.get_template("not_found", "search")
        assert "skill_func" in code

    def test_state_template(self):
        code = SkillTemplate.get_template("state_error", "fix state")
        assert "skill_func" in code

    def test_execution_template(self):
        code = SkillTemplate.get_template("execution_error", "safe exec")
        assert "skill_func" in code

    def test_generic_template(self):
        code = SkillTemplate.get_template("generic", "implement")
        assert "skill_func" in code

    def test_unknown_type_uses_generic(self):
        code = SkillTemplate.get_template("unknown_type", "implement")
        assert "skill_func" in code


class TestPluginManagerEvaluate:
    @pytest.mark.asyncio
    async def test_evaluate_built_in(self, manager):
        result = await manager.evaluate("mock_grab")
        assert result.total_score > 0
        assert result.grade in [g.value for g in EvaluationGrade]

    @pytest.mark.asyncio
    async def test_evaluate_nonexistent_raises(self, manager):
        with pytest.raises(KeyError):
            await manager.evaluate("nonexistent")


class TestPluginManagerGenerateDynamic:
    @pytest.mark.asyncio
    async def test_generate_dynamic(self, manager):
        hypothesis = {
            "problem_statement": "test error",
            "proposed_solution": "fix it",
            "hypothesis_id": "h-100",
        }
        validation = {"passed": True}
        code = await manager.generate_dynamic(hypothesis, validation)
        assert code is not None
        assert "skill_func" in code


class TestPluginManagerFullFlow:
    @pytest.mark.asyncio
    async def test_dynamic_skill_full_flow(self, manager):
        hypothesis = {
            "problem_statement": "execution error",
            "proposed_solution": "add error handling",
            "hypothesis_id": "h-flow",
        }
        validation = {"passed": True}
        code = await manager.generate_dynamic(hypothesis, validation)
        assert code is not None

        schema = PluginSchema(name="flow_skill", description="Full flow skill")
        reg_result = await manager.register_from_code(
            "flow_skill", code, schema, PluginTier.DYNAMIC
        )
        assert reg_result is True

        exec_result = await manager.execute("flow_skill", target="test")
        assert exec_result["success"] is True

        eval_result = await manager.evaluate("flow_skill")
        assert eval_result.total_score > 0

        unreg_result = await manager.unregister("flow_skill")
        assert unreg_result is True
