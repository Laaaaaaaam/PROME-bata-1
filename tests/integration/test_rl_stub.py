import pytest


class TestRLStub:
    def test_init(self, rl_stub):
        assert rl_stub.exploration_rate == 0.1
        assert rl_stub._total_updates == 0

    @pytest.mark.asyncio
    async def test_select_action(self, rl_stub):
        from prome.meta.rl_stub import RLState

        state = RLState(state_id="test", features={})
        action = await rl_stub.select_action(state)

        assert action is not None
        assert action.action_id is not None

    @pytest.mark.asyncio
    async def test_update(self, rl_stub):
        from prome.meta.rl_stub import RLState, RLAction, RLReward

        state = RLState(state_id="test", features={})
        action = RLAction(action_id="action1", action_type="test", parameters={})
        reward = RLReward(value=1.0, info={})

        await rl_stub.update(state, action, reward)

        assert rl_stub._total_updates == 1

    @pytest.mark.asyncio
    async def test_get_stats(self, rl_stub):
        stats = rl_stub.get_stats()

        assert "total_updates" in stats
        assert "states_known" in stats
        assert "exploration_rate" in stats

    @pytest.mark.asyncio
    async def test_reset(self, rl_stub):
        from prome.meta.rl_stub import RLState, RLAction, RLReward

        state = RLState(state_id="test", features={})
        action = RLAction(action_id="action1", action_type="test", parameters={})
        reward = RLReward(value=1.0, info={})

        await rl_stub.update(state, action, reward)
        assert rl_stub._total_updates == 1

        rl_stub.reset()
        assert rl_stub._total_updates == 0
        assert len(rl_stub._q_table) == 0


class TestRLEnvironmentStub:
    @pytest.mark.asyncio
    async def test_reset(self):
        from prome.meta.rl_stub import RLEnvironmentStub

        env = RLEnvironmentStub()
        state = await env.reset()

        assert state is not None
        assert state.state_id == "initial"

    @pytest.mark.asyncio
    async def test_step(self):
        from prome.meta.rl_stub import RLEnvironmentStub, RLAction

        env = RLEnvironmentStub()
        await env.reset()

        action = RLAction(action_id="test", action_type="test", parameters={})
        new_state, reward, done = await env.step(action)

        assert new_state is not None
        assert reward is not None
        assert isinstance(done, bool)


class TestRLEpisode:
    @pytest.mark.asyncio
    async def test_run_episode(self, rl_stub):
        from prome.meta.rl_stub import RLEnvironmentStub, run_rl_episode

        env = RLEnvironmentStub()
        result = await run_rl_episode(rl_stub, env, max_steps=10)

        assert "total_reward" in result
        assert "steps" in result
        assert result["steps"] <= 10
