"""
假设优先级学习模块
实现假设空间表示、优先级排序、更新验证和冲突解决
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4, UUID
from enum import Enum
import logging
import hashlib

logger = logging.getLogger(__name__)


class HypothesisStatus(Enum):
    PENDING = "pending"
    TESTING = "testing"
    VALIDATED = "validated"
    REJECTED = "rejected"
    CONFLICT = "conflict"


class ConflictType(Enum):
    CONTRADICTION = "contradiction"
    OVERLAP = "overlap"
    INCOMPATIBLE = "incompatible"


@dataclass
class HypothesisFeature:
    feature_id: str
    value: float
    weight: float = 1.0
    description: str = ""


@dataclass
class HypothesisSpace:
    """
    假设空间表示
    使用特征向量表示假设
    """
    hypothesis_id: UUID
    features: Dict[str, HypothesisFeature]
    problem_type: str
    solution_type: str
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_feature_vector(self, feature_order: List[str]) -> np.ndarray:
        vector = np.zeros(len(feature_order))
        for i, feat_id in enumerate(feature_order):
            if feat_id in self.features:
                vector[i] = self.features[feat_id].value * self.features[feat_id].weight
        return vector
    
    def get_feature_dict(self) -> Dict[str, float]:
        return {fid: f.value * f.weight for fid, f in self.features.items()}
    
    def similarity_to(self, other: 'HypothesisSpace', feature_order: List[str]) -> float:
        v1 = self.to_feature_vector(feature_order)
        v2 = other.to_feature_vector(feature_order)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(v1, v2) / (norm1 * norm2))


@dataclass
class HypothesisConflict:
    conflict_id: UUID
    conflict_type: ConflictType
    hypothesis_ids: List[UUID]
    description: str
    resolution_strategy: str = ""
    resolved: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PriorityScore:
    hypothesis_id: UUID
    score: float
    components: Dict[str, float] = field(default_factory=dict)
    rank: int = 0
    confidence: float = 1.0


class HypothesisPriorityLearner:
    """
    假设优先级学习器
    学习假设的优先级排序，支持动态更新和冲突解决
    """
    
    def __init__(
        self,
        feature_dim: int = 10,
        learning_rate: float = 0.01,
        discount_factor: float = 0.95,
        exploration_bonus: float = 0.1
    ):
        self.feature_dim = feature_dim
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_bonus = exploration_bonus
        
        self.feature_order: List[str] = []
        self.hypotheses: Dict[UUID, HypothesisSpace] = {}
        self.priority_scores: Dict[UUID, PriorityScore] = {}
        self.conflicts: List[HypothesisConflict] = []
        
        self.weights = np.random.randn(feature_dim) * 0.1
        self.bias = 0.0
        
        self.verification_history: List[Dict[str, Any]] = []
        self.update_history: List[Dict[str, Any]] = []
        
        self._hypothesis_counts: Dict[str, int] = {}
        self._success_counts: Dict[str, int] = {}
        
        logger.info(f"假设优先级学习器初始化: 特征维度={feature_dim}")
    
    def register_hypothesis(self, hypothesis: HypothesisSpace) -> UUID:
        hid = hypothesis.hypothesis_id
        self.hypotheses[hid] = hypothesis
        
        for feat_id in hypothesis.features:
            if feat_id not in self.feature_order:
                self.feature_order.append(feat_id)
        
        self._update_feature_dim()
        
        initial_score = self._compute_initial_priority(hypothesis)
        self.priority_scores[hid] = PriorityScore(
            hypothesis_id=hid,
            score=initial_score,
            components={"initial": initial_score},
            confidence=0.5
        )
        
        problem_type = hypothesis.problem_type
        self._hypothesis_counts[problem_type] = self._hypothesis_counts.get(problem_type, 0) + 1
        
        self._check_conflicts(hypothesis)
        
        logger.info(f"注册假设: {hid}, 初始优先级={initial_score:.4f}")
        return hid
    
    def _update_feature_dim(self):
        new_dim = len(self.feature_order)
        if new_dim > self.feature_dim:
            old_weights = self.weights.copy()
            self.feature_dim = new_dim
            self.weights = np.zeros(new_dim)
            self.weights[:len(old_weights)] = old_weights
    
    def _compute_initial_priority(self, hypothesis: HypothesisSpace) -> float:
        feature_vector = hypothesis.to_feature_vector(self.feature_order)
        
        if len(feature_vector) < len(self.weights):
            padded = np.zeros(len(self.weights))
            padded[:len(feature_vector)] = feature_vector
            feature_vector = padded
        elif len(feature_vector) > len(self.weights):
            feature_vector = feature_vector[:len(self.weights)]
        
        base_score = float(np.dot(self.weights, feature_vector) + self.bias)
        
        problem_type = hypothesis.problem_type
        total = self._hypothesis_counts.get(problem_type, 0)
        success = self._success_counts.get(problem_type, 0)
        success_rate = success / total if total > 0 else 0.5
        
        exploration = self.exploration_bonus / (total + 1)
        
        return base_score + 0.5 * success_rate + exploration
    
    def _check_conflicts(self, new_hypothesis: HypothesisSpace):
        new_id = new_hypothesis.hypothesis_id
        
        for hid, existing in self.hypotheses.items():
            if hid == new_id:
                continue
            
            similarity = new_hypothesis.similarity_to(existing, self.feature_order)
            
            if similarity > 0.9:
                if self._are_contradictory(new_hypothesis, existing):
                    conflict = HypothesisConflict(
                        conflict_id=uuid4(),
                        conflict_type=ConflictType.CONTRADICTION,
                        hypothesis_ids=[new_id, hid],
                        description=f"假设冲突: 相似度={similarity:.2f}, 存在矛盾"
                    )
                    self.conflicts.append(conflict)
                    logger.warning(f"检测到矛盾冲突: {new_id} vs {hid}")
            
            elif similarity > 0.7:
                if new_hypothesis.solution_type != existing.solution_type:
                    conflict = HypothesisConflict(
                        conflict_id=uuid4(),
                        conflict_type=ConflictType.INCOMPATIBLE,
                        hypothesis_ids=[new_id, hid],
                        description=f"假设不兼容: 相似度={similarity:.2f}, 解决方案类型不同"
                    )
                    self.conflicts.append(conflict)
                    logger.warning(f"检测到不兼容冲突: {new_id} vs {hid}")
    
    def _are_contradictory(self, h1: HypothesisSpace, h2: HypothesisSpace) -> bool:
        for feat_id in h1.features:
            if feat_id in h2.features:
                v1 = h1.features[feat_id].value
                v2 = h2.features[feat_id].value
                if v1 * v2 < 0 and abs(v1 - v2) > 1.0:
                    return True
        return False
    
    def update_priority(
        self,
        hypothesis_id: UUID,
        verification_result: Dict[str, Any]
    ) -> float:
        if hypothesis_id not in self.hypotheses:
            logger.warning(f"假设不存在: {hypothesis_id}")
            return 0.0
        
        hypothesis = self.hypotheses[hypothesis_id]
        success = verification_result.get("success", False)
        reward = verification_result.get("reward", 0.0)
        feedback = verification_result.get("feedback", {})
        
        feature_vector = hypothesis.to_feature_vector(self.feature_order)
        if len(feature_vector) < len(self.weights):
            padded = np.zeros(len(self.weights))
            padded[:len(feature_vector)] = feature_vector
            feature_vector = padded
        elif len(feature_vector) > len(self.weights):
            feature_vector = feature_vector[:len(self.weights)]
        
        old_priority = self.priority_scores[hypothesis_id].score
        
        td_error = reward - old_priority
        self.weights += self.learning_rate * td_error * feature_vector
        self.bias += self.learning_rate * td_error
        
        new_priority = float(np.dot(self.weights, feature_vector) + self.bias)
        
        problem_type = hypothesis.problem_type
        if success:
            self._success_counts[problem_type] = self._success_counts.get(problem_type, 0) + 1
        
        self.priority_scores[hypothesis_id] = PriorityScore(
            hypothesis_id=hypothesis_id,
            score=new_priority,
            components={
                "base": float(np.dot(self.weights, feature_vector)),
                "bias": self.bias,
                "reward": reward
            },
            confidence=min(1.0, self.priority_scores[hypothesis_id].confidence + 0.1)
        )
        
        self.verification_history.append({
            "hypothesis_id": str(hypothesis_id),
            "success": success,
            "reward": reward,
            "old_priority": old_priority,
            "new_priority": new_priority,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.debug(
            f"更新假设优先级: {hypothesis_id}, "
            f"{old_priority:.4f} -> {new_priority:.4f}"
        )
        
        return new_priority
    
    def rank_hypotheses(
        self,
        status_filter: Optional[HypothesisStatus] = None
    ) -> List[PriorityScore]:
        ranked = []
        
        for hid, score in self.priority_scores.items():
            if hid not in self.hypotheses:
                continue
            
            ranked.append(score)
        
        ranked.sort(key=lambda x: x.score, reverse=True)
        
        for i, score in enumerate(ranked):
            score.rank = i + 1
        
        return ranked
    
    def get_top_k_hypotheses(
        self,
        k: int = 5,
        exclude_conflicting: bool = True
    ) -> List[Tuple[HypothesisSpace, PriorityScore]]:
        ranked = self.rank_hypotheses()
        
        if exclude_conflicting:
            conflicting_ids = set()
            for conflict in self.conflicts:
                if not conflict.resolved:
                    conflicting_ids.update(conflict.hypothesis_ids)
            ranked = [s for s in ranked if s.hypothesis_id not in conflicting_ids]
        
        top_k = ranked[:k]
        result = []
        for score in top_k:
            if score.hypothesis_id in self.hypotheses:
                result.append((self.hypotheses[score.hypothesis_id], score))
        
        return result
    
    def resolve_conflict(
        self,
        conflict_id: UUID,
        strategy: str = "highest_priority"
    ) -> bool:
        conflict = None
        for c in self.conflicts:
            if c.conflict_id == conflict_id:
                conflict = c
                break
        
        if conflict is None or conflict.resolved:
            return False
        
        if strategy == "highest_priority":
            scores = [
                (hid, self.priority_scores.get(hid, PriorityScore(hid, 0)).score)
                for hid in conflict.hypothesis_ids
            ]
            scores.sort(key=lambda x: x[1], reverse=True)
            winner_id = scores[0][0]
            
            for hid, _ in scores[1:]:
                if hid in self.priority_scores:
                    self.priority_scores[hid].score *= 0.5
            
            conflict.resolution_strategy = f"highest_priority: winner={winner_id}"
        
        elif strategy == "merge":
            conflict.resolution_strategy = "merge: combined hypotheses"
        
        elif strategy == "random":
            import random
            winner_id = random.choice(conflict.hypothesis_ids)
            conflict.resolution_strategy = f"random: winner={winner_id}"
        
        conflict.resolved = True
        logger.info(f"解决冲突: {conflict_id}, 策略={strategy}")
        
        return True
    
    def get_conflicts(self, unresolved_only: bool = True) -> List[HypothesisConflict]:
        if unresolved_only:
            return [c for c in self.conflicts if not c.resolved]
        return self.conflicts.copy()
    
    def batch_update(
        self,
        updates: List[Tuple[UUID, Dict[str, Any]]]
    ) -> Dict[UUID, float]:
        results = {}
        for hypothesis_id, verification_result in updates:
            new_priority = self.update_priority(hypothesis_id, verification_result)
            results[hypothesis_id] = new_priority
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        total = len(self.hypotheses)
        by_status = {}
        for h in self.hypotheses.values():
            status = h.context.get("status", "unknown")
            by_status[status] = by_status.get(status, 0) + 1
        
        return {
            "total_hypotheses": total,
            "by_status": by_status,
            "total_conflicts": len(self.conflicts),
            "unresolved_conflicts": len([c for c in self.conflicts if not c.resolved]),
            "feature_dim": self.feature_dim,
            "verification_count": len(self.verification_history),
            "success_rates": {
                pt: self._success_counts.get(pt, 0) / self._hypothesis_counts.get(pt, 1)
                for pt in self._hypothesis_counts
            }
        }
    
    def export_state(self) -> Dict[str, Any]:
        return {
            "weights": self.weights.tolist(),
            "bias": self.bias,
            "feature_order": self.feature_order,
            "feature_dim": self.feature_dim,
            "learning_rate": self.learning_rate,
            "discount_factor": self.discount_factor,
            "exploration_bonus": self.exploration_bonus
        }
    
    def import_state(self, state: Dict[str, Any]) -> None:
        self.weights = np.array(state["weights"])
        self.bias = state["bias"]
        self.feature_order = state["feature_order"]
        self.feature_dim = state["feature_dim"]
        self.learning_rate = state.get("learning_rate", self.learning_rate)
        self.discount_factor = state.get("discount_factor", self.discount_factor)
        self.exploration_bonus = state.get("exploration_bonus", self.exploration_bonus)
