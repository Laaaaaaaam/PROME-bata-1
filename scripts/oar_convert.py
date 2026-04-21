"""
P0-pre-2: OAR格式转换脚本

实现以下转换函数：
1. ActionResult → Reaction
2. ExecutionLog → Reaction
3. ActionEdge → UnifiedAction

目标：验证现有数据结构能否映射到OAR统一格式
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from uuid import uuid4


# ============================================================
# OAR目标数据结构定义（简化版，用于P0-pre验证）
# ============================================================

class Observation:
    """统一的感知数据"""
    def __init__(self, state_id: str, timestamp: float, elements: Optional[List] = None,
                 raw_frame: Optional[Any] = None, context: Optional[Dict] = None,
                 explored_ratio: float = 0.0):
        self.state_id = state_id
        self.timestamp = timestamp
        self.elements = elements or []
        self.raw_frame = raw_frame
        self.context = context or {}
        self.explored_ratio = explored_ratio
    
    def to_dict(self) -> Dict:
        return {
            "state_id": self.state_id,
            "timestamp": self.timestamp,
            "elements": self.elements,
            "raw_frame": None,  # 序列化时忽略
            "context": self.context,
            "explored_ratio": self.explored_ratio
        }


class UnifiedAction:
    """统一的动作数据"""
    def __init__(self, action_id: str, skill_name: str, parameters: Dict,
                 from_state_id: str, expected_outcome: Dict, reasoning: Optional[str] = None):
        self.action_id = action_id
        self.skill_name = skill_name
        self.parameters = parameters
        self.from_state_id = from_state_id
        self.expected_outcome = expected_outcome
        self.reasoning = reasoning
    
    def to_dict(self) -> Dict:
        return {
            "action_id": self.action_id,
            "skill_name": self.skill_name,
            "parameters": self.parameters,
            "from_state_id": self.from_state_id,
            "expected_outcome": self.expected_outcome,
            "reasoning": self.reasoning
        }


class Reaction:
    """统一的反应数据"""
    def __init__(self, reaction_id: str, action_id: str, success: bool,
                 actual_observation: Optional[Dict] = None, error_type: Optional[str] = None,
                 error_message: Optional[str] = None, duration_ms: float = 0.0,
                 reward: float = 0.0, knowledge_hints: Optional[List[str]] = None):
        self.reaction_id = reaction_id
        self.action_id = action_id
        self.success = success
        self.actual_observation = actual_observation
        self.error_type = error_type
        self.error_message = error_message
        self.duration_ms = duration_ms
        self.reward = reward
        self.knowledge_hints = knowledge_hints or []
    
    def to_dict(self) -> Dict:
        return {
            "reaction_id": self.reaction_id,
            "action_id": self.action_id,
            "success": self.success,
            "actual_observation": self.actual_observation,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "reward": self.reward,
            "knowledge_hints": self.knowledge_hints
        }


# ============================================================
# 转换函数
# ============================================================

# 错误类型映射表
ERROR_TYPE_MAP = {
    "not_found": "not_found",
    "timeout": "timeout",
    "parameter_error": "parameter_error",
    "permission_error": "permission_error",
    "network_error": "network_error",
    "resource_error": "resource_error",
    "state_error": "state_error",
    "execution_error": "execution_error",
    # 兼容旧格式
    "元素未找到": "not_found",
    "操作超时": "timeout",
    "响应超时": "timeout",
    "参数格式错误": "parameter_error",
    "权限不足": "permission_error",
    "网络连接失败": "network_error",
    "资源不可用": "resource_error",
    "状态不一致": "state_error",
    "执行异常": "execution_error",
}


def map_error_type(error_message: Optional[str], error_type_hint: Optional[str] = None) -> Optional[str]:
    """从错误消息或提示中提取error_type"""
    if error_type_hint and error_type_hint in ERROR_TYPE_MAP:
        return ERROR_TYPE_MAP[error_type_hint]
    
    if error_message:
        for key, mapped_type in ERROR_TYPE_MAP.items():
            if key in error_message:
                return mapped_type
    
    return "execution_error" if error_message else None


def convert_action_result_to_reaction(action_result: Dict, action_edge: Optional[Dict] = None) -> Reaction:
    """
    ActionResult → Reaction 转换
    
    映射关系：
    - reaction_id: 新生成UUID
    - action_id: 从action_result.metadata或生成
    - success: 直接映射
    - actual_observation: 从after_state_id构建（不完整）
    - error_type: 从message推导（部分映射）
    - error_message: 直接映射message
    - duration_ms: 直接映射execution_time_ms
    - reward: 从action_edge.avg_reward推导（如果有）
    - knowledge_hints: 标记为"待设计"
    """
    
    # 生成reaction_id
    reaction_id = str(uuid4())
    
    # action_id：如果metadata中有skill_name，使用它生成
    action_id = action_result.get("metadata", {}).get("skill_name", f"action_{reaction_id[:8]}")
    
    # success: 直接映射
    success = action_result.get("success", False)
    
    # actual_observation: 从after_state_id构建（注意：不完整，仅P0-pre验证用）
    actual_observation = None
    if action_result.get("after_state_id"):
        actual_observation = Observation(
            state_id=action_result["after_state_id"],
            timestamp=datetime.now(timezone.utc).timestamp(),
            context={"source": "ActionResult", "before_state_id": action_result.get("before_state_id")}
        ).to_dict()
    
    # error_type和error_message
    error_type = None
    error_message = None
    if not success:
        error_message = action_result.get("message", "")
        error_type_hint = action_result.get("metadata", {}).get("error_type")
        error_type = map_error_type(error_message, error_type_hint)
    
    # duration_ms: 直接映射
    duration_ms = action_result.get("execution_time_ms", 0.0)
    
    # reward: 从action_edge推导（如果有）
    reward = 0.0
    if action_edge:
        reward = action_edge.get("avg_reward", 0.0)
    elif success:
        reward = 0.5  # 默认成功奖励
    else:
        reward = -0.3  # 默认失败惩罚
    
    # knowledge_hints: P0-pre阶段标记为待设计
    knowledge_hints = ["[待设计] knowledge_hints需要从上下文推导"]
    
    return Reaction(
        reaction_id=reaction_id,
        action_id=action_id,
        success=success,
        actual_observation=actual_observation,
        error_type=error_type,
        error_message=error_message,
        duration_ms=duration_ms,
        reward=reward,
        knowledge_hints=knowledge_hints
    )


def convert_execution_log_to_reaction(execution_log: Dict) -> Reaction:
    """
    ExecutionLog → Reaction 转换
    
    映射关系：
    - reaction_id: 新生成UUID
    - action_id: 从execution_log.action.action_id或skill_name
    - success: 直接映射
    - actual_observation: 从post_state构建
    - error_type: 从error_delta推导
    - error_message: 从error_delta或actual_feedback提取
    - duration_ms: 无法直接映射（ExecutionLog无此字段）
    - reward: 根据success推导（ExecutionLog无reward字段）
    - knowledge_hints: 标记为"待设计"
    """
    
    # 生成reaction_id
    reaction_id = str(uuid4())
    
    # action_id
    action = execution_log.get("action", {})
    action_id = action.get("action_id", action.get("skill_name", f"action_{reaction_id[:8]}"))
    
    # success: 直接映射
    success = execution_log.get("success", False)
    
    # actual_observation: 从post_state构建
    actual_observation = None
    post_state = execution_log.get("post_state")
    if post_state:
        actual_observation = Observation(
            state_id=post_state.get("state_id", ""),
            timestamp=datetime.now(timezone.utc).timestamp(),
            context={
                "source": "ExecutionLog",
                "pre_state_id": execution_log.get("pre_state", {}).get("state_id"),
                "features": post_state.get("features", {})
            }
        ).to_dict()
    
    # error_type和error_message
    error_type = None
    error_message = None
    if not success:
        error_delta = execution_log.get("error_delta")
        actual_feedback = execution_log.get("actual_feedback", {})
        
        if error_delta:
            error_message = error_delta
            error_type = map_error_type(error_delta)
        elif actual_feedback.get("error"):
            error_message = actual_feedback["error"]
            error_type = map_error_type(actual_feedback["error"])
    
    # duration_ms: ExecutionLog无此字段，标记为缺失
    duration_ms = 0.0  # 无法映射
    
    # reward: ExecutionLog无reward字段，根据success推导
    reward = 0.5 if success else -0.3
    
    # knowledge_hints: P0-pre阶段标记为待设计
    knowledge_hints = ["[待设计] knowledge_hints需要从上下文推导"]
    
    return Reaction(
        reaction_id=reaction_id,
        action_id=action_id,
        success=success,
        actual_observation=actual_observation,
        error_type=error_type,
        error_message=error_message,
        duration_ms=duration_ms,
        reward=reward,
        knowledge_hints=knowledge_hints
    )


def convert_action_edge_to_unified_action(action_edge: Dict) -> UnifiedAction:
    """
    ActionEdge → UnifiedAction 转换
    
    映射关系：
    - action_id: 从edge_id或action.skill_name
    - skill_name: 从action.skill_name
    - parameters: 从action.parameters
    - from_state_id: 直接映射
    - expected_outcome: 从avg_reward+visits推导
    - reasoning: 标记为"待设计"
    """
    
    # action_id
    action_id = action_edge.get("edge_id", f"action_{uuid4().hex[:8]}")
    
    # skill_name
    action = action_edge.get("action", {})
    skill_name = action.get("skill_name", "unknown")
    
    # parameters
    parameters = action.get("parameters", {})
    
    # from_state_id: 直接映射
    from_state_id = action_edge.get("from_state_id", "")
    
    # expected_outcome: 从avg_reward推导
    avg_reward = action_edge.get("avg_reward", 0.0)
    visits = action_edge.get("visits", 0)
    
    # 根据avg_reward构建expected_outcome
    if visits == 0:
        expected_outcome = {
            "confidence": 0.0,
            "description": "未探索的边，无历史数据",
            "estimated_reward": 0.0,
            "data_source": "无"
        }
    else:
        if avg_reward > 0.5:
            outcome_desc = "高成功率操作"
        elif avg_reward > 0:
            outcome_desc = "中等成功率操作"
        elif avg_reward > -0.5:
            outcome_desc = "低成功率操作"
        else:
            outcome_desc = "高风险操作，建议避免"
        
        expected_outcome = {
            "confidence": min(1.0, visits / 20.0),  # 访问次数越多，置信度越高
            "description": outcome_desc,
            "estimated_reward": avg_reward,
            "data_source": f"基于{visits}次执行历史"
        }
    
    # reasoning: 标记为待设计
    reasoning = f"[待设计] reasoning需要LLM生成，当前基于avg_reward={avg_reward}"
    
    return UnifiedAction(
        action_id=action_id,
        skill_name=skill_name,
        parameters=parameters,
        from_state_id=from_state_id,
        expected_outcome=expected_outcome,
        reasoning=reasoning
    )


# ============================================================
# 批量转换和验证
# ============================================================

def load_samples(filepath: str) -> List[Dict]:
    """加载样本数据"""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def convert_all_samples():
    """执行全部转换并输出结果"""
    
    print("=" * 60)
    print("P0-pre-2: OAR格式转换")
    print("=" * 60)
    
    # 加载样本
    ar_samples = load_samples("data/samples/action_result_samples.json")
    el_samples = load_samples("data/samples/execution_log_samples.json")
    ae_samples = load_samples("data/samples/action_edge_samples.json")
    
    print(f"\n加载样本:")
    print(f"  ActionResult: {len(ar_samples)} 条")
    print(f"  ExecutionLog: {len(el_samples)} 条")
    print(f"  ActionEdge:   {len(ae_samples)} 条")
    
    # 转换ActionResult → Reaction
    print("\n" + "-" * 40)
    print("转换: ActionResult → Reaction")
    print("-" * 40)
    
    ar_reactions = []
    for i, ar in enumerate(ar_samples):
        # 尝试匹配对应的ActionEdge（简单匹配）
        matching_edge = None
        if i < len(ae_samples):
            matching_edge = ae_samples[i]
        
        reaction = convert_action_result_to_reaction(ar, matching_edge)
        ar_reactions.append(reaction.to_dict())
        
        status = "成功" if reaction.success else f"失败(error_type={reaction.error_type})"
        print(f"  [{i+1}] {ar.get('metadata', {}).get('scenario', 'unknown')}: {status}")
    
    # 转换ExecutionLog → Reaction
    print("\n" + "-" * 40)
    print("转换: ExecutionLog → Reaction")
    print("-" * 40)
    
    el_reactions = []
    for i, el in enumerate(el_samples):
        reaction = convert_execution_log_to_reaction(el)
        el_reactions.append(reaction.to_dict())
        
        status = "成功" if reaction.success else f"失败(error_type={reaction.error_type})"
        print(f"  [{i+1}] {el.get('action', {}).get('skill_name', 'unknown')}: {status}")
    
    # 转换ActionEdge → UnifiedAction
    print("\n" + "-" * 40)
    print("转换: ActionEdge → UnifiedAction")
    print("-" * 40)
    
    unified_actions = []
    for i, ae in enumerate(ae_samples):
        ua = convert_action_edge_to_unified_action(ae)
        unified_actions.append(ua.to_dict())
        
        print(f"  [{i+1}] {ua.skill_name}: expected_outcome={ua.expected_outcome['description']}")
    
    # 保存转换结果
    os.makedirs("data/samples", exist_ok=True)
    
    with open("data/samples/converted_reactions_from_ar.json", "w", encoding="utf-8") as f:
        json.dump(ar_reactions, f, indent=2, ensure_ascii=False)
    print(f"\n保存: data/samples/converted_reactions_from_ar.json ({len(ar_reactions)} 条)")
    
    with open("data/samples/converted_reactions_from_el.json", "w", encoding="utf-8") as f:
        json.dump(el_reactions, f, indent=2, ensure_ascii=False)
    print(f"保存: data/samples/converted_reactions_from_el.json ({len(el_reactions)} 条)")
    
    with open("data/samples/converted_unified_actions.json", "w", encoding="utf-8") as f:
        json.dump(unified_actions, f, indent=2, ensure_ascii=False)
    print(f"保存: data/samples/converted_unified_actions.json ({len(unified_actions)} 条)")
    
    print("\n" + "=" * 60)
    print("转换完成！")
    print("=" * 60)
    
    return ar_reactions, el_reactions, unified_actions


if __name__ == "__main__":
    convert_all_samples()
