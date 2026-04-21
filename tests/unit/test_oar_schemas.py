"""
OAR数据结构单元测试

验证所有Pydantic模型的正确性、验证器逻辑和属性方法

运行方式:
    pytest tests/unit/test_oar_schemas.py -v
"""

import pytest
from datetime import datetime
from uuid import uuid4

from src.prome.foundation.oar_schemas import (
    Observation,
    UnifiedAction,
    Reaction,
    Knowledge,
    OARTrajectory,
    ErrorType,
    KnowledgeType,
    ReactionStatus
)


# ============================================================
# Observation 测试
# ============================================================

class TestObservation:
    """Observation模型测试"""
    
    def test_create_minimal_observation(self):
        """测试创建最小化的Observation"""
        obs = Observation()
        
        assert obs.state_id is not None
        assert isinstance(obs.state_id, str)
        assert obs.timestamp > 0
        assert obs.elements == []
        assert obs.raw_frame is None
        assert obs.context == {}
        assert obs.explored_ratio == 0.0
    
    def test_create_full_observation(self):
        """测试创建完整的Observation"""
        obs = Observation(
            state_id="test_state_001",
            timestamp=1234567890.0,
            elements=[{"type": "button", "text": "Click"}],
            raw_frame="/path/to/frame.png",
            context={"page": "login", "task": "authenticate"},
            explored_ratio=0.75
        )
        
        assert obs.state_id == "test_state_001"
        assert obs.timestamp == 1234567890.0
        assert len(obs.elements) == 1
        assert obs.elements[0]["type"] == "button"
        assert obs.raw_frame == "/path/to/frame.png"
        assert obs.context["page"] == "login"
        assert obs.explored_ratio == 0.75
    
    def test_explored_ratio_validation(self):
        """测试explored_range范围验证"""
        # 有效值
        obs1 = Observation(explored_ratio=0.0)
        obs2 = Observation(explored_ratio=1.0)
        obs3 = Observation(explored_ratio=0.5)
        
        assert obs1.explored_ratio == 0.0
        assert obs2.explored_ratio == 1.0
        assert obs3.explored_ratio == 0.5
    
    def test_explored_ratio_out_of_range(self):
        """测试explored_ratio超出范围"""
        with pytest.raises(Exception):  # Pydantic ValidationError
            Observation(explored_ratio=-0.1)
        
        with pytest.raises(Exception):
            Observation(explored_ratio=1.1)
    
    def test_element_count_property(self):
        """测试element_count属性"""
        obs = Observation(elements=[
            {"type": "button"},
            {"type": "input"},
            {"type": "label"}
        ])
        
        assert obs.element_count == 3
    
    def test_is_fully_explored_property(self):
        """测试is_fully_explored属性"""
        obs1 = Observation(explored_ratio=0.99)
        obs2 = Observation(explored_ratio=1.0)
        
        assert not obs1.is_fully_explored
        assert obs2.is_fully_explored
    
    def test_elements_validation(self):
        """测试elements格式验证"""
        # 有效元素
        obs = Observation(elements=[{"type": "button"}])
        assert len(obs.elements) == 1
        
        # 无效元素（非字典）
        with pytest.raises(Exception):
            Observation(elements=["not_a_dict"])


# ============================================================
# UnifiedAction 测试
# ============================================================

class TestUnifiedAction:
    """UnifiedAction模型测试"""
    
    def test_create_minimal_action(self):
        """测试创建最小化的UnifiedAction"""
        action = UnifiedAction(
            skill_name="click_button",
            from_state_id="state_001"
        )
        
        assert action.action_id is not None
        assert action.skill_name == "click_button"
        assert action.parameters == {}
        assert action.from_state_id == "state_001"
        assert action.expected_outcome == {}
        assert action.reasoning is None
    
    def test_create_full_action(self):
        """测试创建完整的UnifiedAction"""
        action = UnifiedAction(
            action_id="action_001",
            skill_name="submit_form",
            parameters={"field1": "value1", "field2": "value2"},
            from_state_id="state_001",
            expected_outcome={
                "description": "表单提交成功",
                "estimated_reward": 0.8,
                "confidence": 0.9
            },
            reasoning="用户需要提交表单以完成任务"
        )
        
        assert action.action_id == "action_001"
        assert action.skill_name == "submit_form"
        assert len(action.parameters) == 2
        assert action.expected_outcome["description"] == "表单提交成功"
        assert action.reasoning == "用户需要提交表单以完成任务"
    
    def test_skill_name_validation(self):
        """测试skill_name验证"""
        # 空skill_name应失败
        with pytest.raises(Exception):
            UnifiedAction(skill_name="", from_state_id="state_001")
    
    def test_from_state_id_required(self):
        """测试from_state_id必需"""
        with pytest.raises(Exception):
            UnifiedAction(skill_name="click_button")
    
    def test_has_reasoning_property(self):
        """测试has_reasoning属性"""
        action1 = UnifiedAction(
            skill_name="click",
            from_state_id="state_001",
            reasoning="some reasoning"
        )
        action2 = UnifiedAction(
            skill_name="click",
            from_state_id="state_001"
        )
        
        assert action1.has_reasoning
        assert not action2.has_reasoning


# ============================================================
# Reaction 测试
# ============================================================

class TestReaction:
    """Reaction模型测试"""
    
    def test_create_successful_reaction(self):
        """测试创建成功的Reaction"""
        reaction = Reaction(
            action_id="action_001",
            success=True,
            duration_ms=150.0,
            reward=0.8
        )
        
        assert reaction.reaction_id is not None
        assert reaction.action_id == "action_001"
        assert reaction.success is True
        assert reaction.error_type is None
        assert reaction.error_message is None
        assert reaction.duration_ms == 150.0
        assert reaction.reward == 0.8
        assert reaction.status == ReactionStatus.PENDING
    
    def test_create_failed_reaction_with_error_type(self):
        """测试创建失败的Reaction（含error_type）"""
        reaction = Reaction(
            action_id="action_001",
            success=False,
            error_type=ErrorType.TIMEOUT,
            error_message="操作超时",
            duration_ms=5000.0,
            reward=-0.5
        )
        
        assert reaction.success is False
        assert reaction.error_type == ErrorType.TIMEOUT
        assert reaction.error_message == "操作超时"
        assert reaction.reward == -0.5
    
    def test_create_failed_reaction_with_error_message_only(self):
        """测试创建失败的Reaction（仅error_message）"""
        reaction = Reaction(
            action_id="action_001",
            success=False,
            error_message="未知错误"
        )
        
        assert reaction.success is False
        assert reaction.error_type is None
        assert reaction.error_message == "未知错误"
    
    def test_successful_reaction_cannot_have_error_type(self):
        """测试成功反应不能有error_type"""
        with pytest.raises(Exception):
            Reaction(
                action_id="action_001",
                success=True,
                error_type=ErrorType.TIMEOUT
            )
    
    def test_successful_reaction_cannot_have_error_message(self):
        """测试成功反应不能有error_message"""
        with pytest.raises(Exception):
            Reaction(
                action_id="action_001",
                success=True,
                error_message="some error"
            )
    
    def test_failed_reaction_must_have_error_info(self):
        """测试失败反应必须有错误信息"""
        with pytest.raises(Exception):
            Reaction(
                action_id="action_001",
                success=False
            )
    
    def test_reward_validation(self):
        """测试reward范围验证"""
        # 有效值
        r1 = Reaction(action_id="a1", success=True, reward=-1.0)
        r2 = Reaction(action_id="a1", success=True, reward=0.0)
        r3 = Reaction(action_id="a1", success=True, reward=1.0)
        
        assert r1.reward == -1.0
        assert r2.reward == 0.0
        assert r3.reward == 1.0
    
    def test_reward_out_of_range(self):
        """测试reward超出范围"""
        with pytest.raises(Exception):
            Reaction(action_id="a1", success=True, reward=-1.1)
        
        with pytest.raises(Exception):
            Reaction(action_id="a1", success=True, reward=1.1)
    
    def test_duration_ms_validation(self):
        """测试duration_ms验证"""
        r = Reaction(action_id="a1", success=True, duration_ms=0.0)
        assert r.duration_ms == 0.0
        
        with pytest.raises(Exception):
            Reaction(action_id="a1", success=True, duration_ms=-1.0)
    
    def test_has_error_property(self):
        """测试has_error属性"""
        r1 = Reaction(action_id="a1", success=True)
        r2 = Reaction(
            action_id="a1",
            success=False,
            error_message="error"
        )
        
        assert not r1.has_error
        assert r2.has_error
    
    def test_is_processable_property(self):
        """测试is_processable属性"""
        r1 = Reaction(action_id="a1", success=True, status=ReactionStatus.PENDING)
        r2 = Reaction(action_id="a1", success=True, status=ReactionStatus.COMPLETED)
        r3 = Reaction(
            action_id="a1",
            success=False,
            error_message="error",
            status=ReactionStatus.FAILED
        )
        
        assert not r1.is_processable
        assert r2.is_processable
        assert r3.is_processable
    
    def test_to_knowledge_hint_success(self):
        """测试to_knowledge_hint（成功情况）"""
        r = Reaction(
            action_id="action_001",
            success=True,
            reward=0.8
        )
        
        hint = r.to_knowledge_hint()
        assert "成功执行" in hint
        assert "0.80" in hint
    
    def test_to_knowledge_hint_failure(self):
        """测试to_knowledge_hint（失败情况）"""
        r = Reaction(
            action_id="action_001",
            success=False,
            error_type=ErrorType.TIMEOUT,
            error_message="超时"
        )
        
        hint = r.to_knowledge_hint()
        assert "失败" in hint
        assert "timeout" in hint


# ============================================================
# Knowledge 测试
# ============================================================

class TestKnowledge:
    """Knowledge模型测试"""
    
    def test_create_minimal_knowledge(self):
        """测试创建最小化的Knowledge"""
        knowledge = Knowledge(
            source_reaction_ids=["reaction_001"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"pattern": "click_button_before_submit"}
        )
        
        assert knowledge.knowledge_id is not None
        assert knowledge.knowledge_type == KnowledgeType.EXPERIENCE
        assert knowledge.confidence == 0.0
        assert knowledge.version == "v1"
        assert knowledge.applicable_states == []
    
    def test_create_full_knowledge(self):
        """测试创建完整的Knowledge"""
        knowledge = Knowledge(
            knowledge_id="knowledge_001",
            source_reaction_ids=["r1", "r2", "r3"],
            knowledge_type=KnowledgeType.CAUSAL,
            content={
                "condition": "element_not_found",
                "cause": "page_not_loaded",
                "solution": "wait_for_page_load"
            },
            confidence=0.85,
            applicable_states=["state_001", "state_002"],
            version="v2"
        )
        
        assert knowledge.knowledge_id == "knowledge_001"
        assert knowledge.knowledge_type == KnowledgeType.CAUSAL
        assert knowledge.confidence == 0.85
        assert len(knowledge.source_reaction_ids) == 3
        assert knowledge.content["condition"] == "element_not_found"
        assert len(knowledge.applicable_states) == 2
        assert knowledge.version == "v2"
    
    def test_content_validation(self):
        """测试content非空验证"""
        with pytest.raises(Exception):
            Knowledge(
                source_reaction_ids=["r1"],
                knowledge_type=KnowledgeType.EXPERIENCE,
                content={}
            )
    
    def test_source_reaction_ids_required(self):
        """测试source_reaction_ids必需"""
        with pytest.raises(Exception):
            Knowledge(
                knowledge_type=KnowledgeType.EXPERIENCE,
                content={"key": "value"}
            )
    
    def test_confidence_validation(self):
        """测试confidence范围验证"""
        k1 = Knowledge(
            source_reaction_ids=["r1"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"},
            confidence=0.0
        )
        k2 = Knowledge(
            source_reaction_ids=["r1"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"},
            confidence=1.0
        )
        
        assert k1.confidence == 0.0
        assert k2.confidence == 1.0
    
    def test_confidence_out_of_range(self):
        """测试confidence超出范围"""
        with pytest.raises(Exception):
            Knowledge(
                source_reaction_ids=["r1"],
                knowledge_type=KnowledgeType.EXPERIENCE,
                content={"k": "v"},
                confidence=-0.1
            )
        
        with pytest.raises(Exception):
            Knowledge(
                source_reaction_ids=["r1"],
                knowledge_type=KnowledgeType.EXPERIENCE,
                content={"k": "v"},
                confidence=1.1
            )
    
    def test_is_reliable_property(self):
        """测试is_reliable属性"""
        k1 = Knowledge(
            source_reaction_ids=["r1"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"},
            confidence=0.6
        )
        k2 = Knowledge(
            source_reaction_ids=["r1"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"},
            confidence=0.7
        )
        k3 = Knowledge(
            source_reaction_ids=["r1"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"},
            confidence=0.9
        )
        
        assert not k1.is_reliable
        assert k2.is_reliable
        assert k3.is_reliable
    
    def test_source_count_property(self):
        """测试source_count属性"""
        k = Knowledge(
            source_reaction_ids=["r1", "r2", "r3", "r4"],
            knowledge_type=KnowledgeType.EXPERIENCE,
            content={"k": "v"}
        )
        
        assert k.source_count == 4


# ============================================================
# OARTrajectory 测试
# ============================================================

class TestOARTrajectory:
    """OARTrajectory模型测试"""
    
    def _create_valid_trajectory(self) -> OARTrajectory:
        """创建有效的轨迹（辅助方法）"""
        obs = Observation(state_id="state_001")
        action = UnifiedAction(
            action_id="action_001",
            skill_name="click_button",
            from_state_id="state_001"
        )
        reaction = Reaction(
            action_id="action_001",
            success=True,
            duration_ms=150.0,
            reward=0.8
        )
        
        return OARTrajectory(
            observation=obs,
            action=action,
            reaction=reaction
        )
    
    def test_create_valid_trajectory(self):
        """测试创建有效的轨迹"""
        traj = self._create_valid_trajectory()
        
        assert traj.trajectory_id is not None
        assert traj.observation.state_id == "state_001"
        assert traj.action.action_id == "action_001"
        assert traj.reaction.success is True
    
    def test_trajectory_state_id_consistency(self):
        """测试轨迹状态ID一致性"""
        obs = Observation(state_id="state_001")
        action = UnifiedAction(
            action_id="action_001",
            skill_name="click",
            from_state_id="state_002"  # 不匹配
        )
        reaction = Reaction(
            action_id="action_001",
            success=True
        )
        
        with pytest.raises(Exception):
            OARTrajectory(
                observation=obs,
                action=action,
                reaction=reaction
            )
    
    def test_trajectory_action_id_consistency(self):
        """测试轨迹动作ID一致性"""
        obs = Observation(state_id="state_001")
        action = UnifiedAction(
            action_id="action_001",
            skill_name="click",
            from_state_id="state_001"
        )
        reaction = Reaction(
            action_id="action_002",  # 不匹配
            success=True
        )
        
        with pytest.raises(Exception):
            OARTrajectory(
                observation=obs,
                action=action,
                reaction=reaction
            )
    
    def test_is_successful_property(self):
        """测试is_successful属性"""
        traj_success = self._create_valid_trajectory()
        assert traj_success.is_successful
        
        # 创建失败轨迹
        obs = Observation(state_id="state_001")
        action = UnifiedAction(
            action_id="action_002",
            skill_name="click",
            from_state_id="state_001"
        )
        reaction = Reaction(
            action_id="action_002",
            success=False,
            error_message="error"
        )
        traj_failed = OARTrajectory(
            observation=obs,
            action=action,
            reaction=reaction
        )
        
        assert not traj_failed.is_successful
    
    def test_duration_ms_property(self):
        """测试duration_ms属性"""
        traj = self._create_valid_trajectory()
        
        assert traj.duration_ms == 150.0


# ============================================================
# 集成测试
# ============================================================

class TestOARIntegration:
    """OAR数据流集成测试"""
    
    def test_full_oar_cycle(self):
        """测试完整的OAR循环"""
        # 1. 创建Observation
        obs = Observation(
            state_id="login_page",
            elements=[
                {"type": "input", "id": "username"},
                {"type": "input", "id": "password"},
                {"type": "button", "id": "submit"}
            ],
            context={"page": "login"},
            explored_ratio=0.5
        )
        
        # 2. 创建UnifiedAction
        action = UnifiedAction(
            action_id="login_action",
            skill_name="submit_login_form",
            parameters={
                "username": "test_user",
                "password": "test_pwd"
            },
            from_state_id=obs.state_id,
            expected_outcome={
                "description": "跳转到dashboard页面",
                "estimated_reward": 0.9,
                "confidence": 0.8
            },
            reasoning="用户需要登录以访问系统"
        )
        
        # 3. 创建Reaction（成功）
        reaction_success = Reaction(
            action_id=action.action_id,
            success=True,
            actual_observation=Observation(
                state_id="dashboard_page",
                context={"page": "dashboard"}
            ),
            duration_ms=250.0,
            reward=0.9
        )
        
        # 验证成功轨迹
        traj_success = OARTrajectory(
            observation=obs,
            action=action,
            reaction=reaction_success
        )
        
        assert traj_success.is_successful
        assert traj_success.observation.state_id == "login_page"
        assert traj_success.reaction.actual_observation.state_id == "dashboard_page"
        
        # 4. 创建Reaction（失败）
        reaction_failure = Reaction(
            action_id=action.action_id,
            success=False,
            error_type=ErrorType.PERMISSION_ERROR,
            error_message="用户名或密码错误",
            duration_ms=200.0,
            reward=-0.5
        )
        
        traj_failure = OARTrajectory(
            observation=obs,
            action=action,
            reaction=reaction_failure
        )
        
        assert not traj_failure.is_successful
        assert traj_failure.reaction.error_type == ErrorType.PERMISSION_ERROR
    
    def test_knowledge_extraction_from_reactions(self):
        """测试从Reaction提取Knowledge"""
        # 模拟多个失败反应
        failed_reactions = [
            Reaction(
                action_id="click_hidden_element",
                success=False,
                error_type=ErrorType.NOT_FOUND,
                error_message="元素被遮挡",
                reward=-0.3
            ),
            Reaction(
                action_id="click_hidden_element",
                success=False,
                error_type=ErrorType.NOT_FOUND,
                error_message="元素不可见",
                reward=-0.3
            )
        ]
        
        # 提取因果知识
        causal_knowledge = Knowledge(
            source_reaction_ids=[r.reaction_id for r in failed_reactions],
            knowledge_type=KnowledgeType.CAUSAL,
            content={
                "condition": "元素被遮挡或不可见",
                "cause": "元素被其他UI层覆盖或未渲染",
                "solution": "等待元素可见或滚动到元素位置"
            },
            confidence=0.75
        )
        
        assert causal_knowledge.source_count == 2
        assert causal_knowledge.knowledge_type == KnowledgeType.CAUSAL
        assert causal_knowledge.is_reliable
    
    def test_model_serialization(self):
        """测试模型序列化"""
        obs = Observation(state_id="test_state")
        action = UnifiedAction(
            skill_name="click",
            from_state_id="test_state"
        )
        reaction = Reaction(
            action_id=action.action_id,
            success=True,
            duration_ms=100.0
        )
        
        # 测试Pydantic model_dump()
        obs_dict = obs.model_dump()
        action_dict = action.model_dump()
        reaction_dict = reaction.model_dump()
        
        assert isinstance(obs_dict, dict)
        assert isinstance(action_dict, dict)
        assert isinstance(reaction_dict, dict)
        
        assert obs_dict["state_id"] == "test_state"
        assert action_dict["skill_name"] == "click"
        assert reaction_dict["success"] is True
    
    def test_model_deserialization(self):
        """测试模型反序列化"""
        obs_dict = {
            "state_id": "test_state",
            "timestamp": 1234567890.0,
            "elements": [],
            "context": {},
            "explored_ratio": 0.5
        }
        
        obs = Observation.model_validate(obs_dict)
        
        assert obs.state_id == "test_state"
        assert obs.timestamp == 1234567890.0
        assert obs.explored_ratio == 0.5
