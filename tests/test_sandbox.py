import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'prome-claw'))

import pytest
import asyncio
import time

from sandbox import (
    SimulationEnvironment,
    TaskType,
    SimObject,
    TaskGoal,
    SimulationSandboxImpl,
    PhysicsEngine,
    EnvironmentPool
)
from core.types import State, Action


class TestSimulationEnvironment:
    def test_environment_initialization(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        assert env.task_type == TaskType.SORTING
        assert env.done is False
        assert env.step_count == 0
        assert len(env.objects) > 0

    def test_environment_reset(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        env.step_count = 5
        env.done = True
        
        state = env.reset()
        
        assert isinstance(state, State)
        assert env.step_count == 0
        assert env.done is False

    def test_environment_step(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        action = Action(skill_name="observe", parameters={})
        
        state, reward, done, info = env.step(action)
        
        assert isinstance(state, State)
        assert isinstance(reward, float)
        assert isinstance(done, bool)
        assert isinstance(info, dict)

    def test_all_task_types(self):
        task_types = [
            TaskType.SORTING,
            TaskType.NAVIGATION,
            TaskType.ASSEMBLY,
            TaskType.DATA_PROCESSING,
            TaskType.OBJECT_MANIPULATION
        ]
        
        for task_type in task_types:
            env = SimulationEnvironment(task_type=task_type)
            assert env.task_type == task_type
            assert env.goal is not None
            assert len(env.objects) > 0

    def test_sorting_task(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        
        action = Action(skill_name="observe", parameters={"target": "all"})
        state, reward, done, info = env.step(action)
        
        assert info["success"] is True

    def test_navigation_task(self):
        env = SimulationEnvironment(task_type=TaskType.NAVIGATION)
        
        action = Action(skill_name="navigate", parameters={"waypoint_id": "waypoint_0"})
        state, reward, done, info = env.step(action)
        
        assert info["success"] is True

    def test_assembly_task(self):
        env = SimulationEnvironment(task_type=TaskType.ASSEMBLY)
        
        action = Action(skill_name="assemble", parameters={"part_id": "part_0"})
        state, reward, done, info = env.step(action)
        
        assert info["success"] is True

    def test_data_processing_task(self):
        env = SimulationEnvironment(task_type=TaskType.DATA_PROCESSING)
        
        action = Action(skill_name="process_data", parameters={"dataset_id": "dataset_0"})
        state, reward, done, info = env.step(action)
        
        assert info["success"] is True

    def test_object_manipulation_task(self):
        env = SimulationEnvironment(task_type=TaskType.OBJECT_MANIPULATION)
        
        action = Action(skill_name="grab", parameters={"target_id": "target_0"})
        state, reward, done, info = env.step(action)
        
        assert info["success"] is True

    def test_performance_sla_initialization(self):
        start_time = time.time()
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        init_time = (time.time() - start_time) * 1000
        
        assert init_time < 1000, f"环境初始化耗时 {init_time:.2f}ms，超过 SLA (<1s)"

    def test_performance_sla_state_transition(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        action = Action(skill_name="observe", parameters={})
        
        start_time = time.time()
        state, reward, done, info = env.step(action)
        step_time = (time.time() - start_time) * 1000
        
        assert step_time < 10, f"状态转换耗时 {step_time:.2f}ms，超过 SLA (<10ms)"

    def test_performance_sla_reward_calculation(self):
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        
        start_time = time.time()
        reward = env._calculate_reward()
        reward_time = (time.time() - start_time) * 1000
        
        assert reward_time < 5, f"奖励计算耗时 {reward_time:.2f}ms，超过 SLA (<5ms)"


class TestSimulationSandboxImpl:
    def test_sandbox_initialization(self):
        sandbox = SimulationSandboxImpl()
        assert sandbox.current_state is None
        assert sandbox.initial_state is None

    def test_sandbox_setup_environment(self):
        sandbox = SimulationSandboxImpl()
        initial_features = {"test": "data"}
        
        sandbox.setup_environment(initial_features)
        
        assert sandbox.current_state is not None
        assert sandbox.initial_state is not None

    def test_sandbox_step(self):
        sandbox = SimulationSandboxImpl()
        sandbox.setup_environment({"test": "data"})
        
        action = Action(skill_name="test", parameters={"param": "value"})
        result = sandbox.step(action)
        
        assert result["success"] is True
        assert "state" in result

    def test_sandbox_reset(self):
        sandbox = SimulationSandboxImpl()
        sandbox.setup_environment({"test": "data"})
        
        state = sandbox.reset()
        
        assert state == sandbox.initial_state


class TestPhysicsEngine:
    def test_physics_engine_initialization(self):
        engine = PhysicsEngine()
        assert engine.time_scale == 1.0
        assert engine.gravity == -9.81

    def test_physics_engine_step(self):
        engine = PhysicsEngine()
        state = {"objects": []}
        action = {"force": {"x": 1.0}}
        
        new_state = engine.step(state, action)
        
        assert "force" in new_state

    def test_physics_engine_calculate_collisions(self):
        engine = PhysicsEngine()
        objects = [{"position": {"x": 0, "y": 0, "z": 0}}]
        
        result = engine.calculate_collisions(objects)
        
        assert len(result) == 1

    def test_physics_engine_apply_forces(self):
        engine = PhysicsEngine()
        objects = [{"position": {"x": 0, "y": 0, "z": 0}}]
        
        result = engine.apply_forces(objects)
        
        assert len(result) == 1
        assert "velocity" in result[0]


class TestEnvironmentPool:
    @pytest.mark.asyncio
    async def test_pool_initialization(self):
        pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING])
        
        assert pool.max_size == 5
        assert TaskType.SORTING in pool.pools
        assert pool.pools[TaskType.SORTING].qsize() == 5

    @pytest.mark.asyncio
    async def test_pool_acquire_release(self):
        pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING])
        
        env = await pool.acquire(TaskType.SORTING)
        assert isinstance(env, SimulationEnvironment)
        assert env.task_type == TaskType.SORTING
        
        await pool.release(env)
        assert pool.pools[TaskType.SORTING].qsize() == 5

    @pytest.mark.asyncio
    async def test_pool_multiple_acquires(self):
        pool = EnvironmentPool(max_size=3, task_types=[TaskType.SORTING])
        
        envs = []
        for _ in range(5):
            env = await pool.acquire(TaskType.SORTING)
            envs.append(env)
        
        assert len(envs) == 5
        
        for env in envs:
            await pool.release(env)

    @pytest.mark.asyncio
    async def test_pool_performance(self):
        pool = EnvironmentPool(max_size=10, task_types=[TaskType.SORTING])
        
        start_time = time.time()
        env = await pool.acquire(TaskType.SORTING)
        acquire_time = (time.time() - start_time) * 1000
        
        assert acquire_time < 10, f"从池中获取环境耗时 {acquire_time:.2f}ms，超过 SLA (<10ms)"
        
        await pool.release(env)

    @pytest.mark.asyncio
    async def test_pool_stats(self):
        pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING])
        
        env = await pool.acquire(TaskType.SORTING)
        await pool.release(env)
        
        stats = pool.get_stats()
        
        assert "total_acquired" in stats
        assert "total_released" in stats
        assert stats["total_acquired"] >= 1
        assert stats["total_released"] >= 1

    @pytest.mark.asyncio
    async def test_pool_warm_up(self):
        pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING])
        await pool.clear(TaskType.SORTING)
        
        await pool.warm_up(TaskType.SORTING, count=3)
        
        assert pool.pools[TaskType.SORTING].qsize() == 3

    @pytest.mark.asyncio
    async def test_pool_health_check(self):
        pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING])
        
        health = await pool.health_check()
        
        assert health["status"] in ["healthy", "warning"]
        assert "pools" in health
        assert "stats" in health

    @pytest.mark.asyncio
    async def test_pool_all_task_types(self):
        task_types = [
            TaskType.SORTING,
            TaskType.NAVIGATION,
            TaskType.ASSEMBLY,
            TaskType.DATA_PROCESSING,
            TaskType.OBJECT_MANIPULATION
        ]
        
        pool = EnvironmentPool(max_size=2, task_types=task_types)
        
        for task_type in task_types:
            env = await pool.acquire(task_type)
            assert env.task_type == task_type
            await pool.release(env)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=prome_claw.sandbox"])
