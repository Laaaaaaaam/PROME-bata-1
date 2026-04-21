"""
技能评估与选择模块
对自我写入的技能进行多维度评估，确保代码质量和安全性
"""
import logging
import time
import traceback
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from ..foundation.schemas import Hypothesis, State, Action, ExecutionLog
from ..sandbox.environment import SimulationEnvironment, TaskType

logger = logging.getLogger(__name__)


class EvaluationGrade(Enum):
    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    FAILED = "failed"


@dataclass
class EvaluationResult:
    skill_name: str
    hypothesis_id: str
    grade: EvaluationGrade = EvaluationGrade.FAILED
    scores: Dict[str, float] = field(default_factory=dict)
    overall_score: float = 0.0
    trial_results: List[Dict[str, Any]] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    recommendation: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()


class SkillEvaluator:
    """
    技能评估器
    在沙盒环境中对新技能进行多轮试错评估
    """

    def __init__(
        self,
        success_threshold: float = 0.7,
        min_trials: int = 3,
        max_trials: int = 5,
        performance_weight: float = 0.4,
        reliability_weight: float = 0.3,
        safety_weight: float = 0.3
    ):
        self.success_threshold = success_threshold
        self.min_trials = min_trials
        self.max_trials = max_trials
        self.performance_weight = performance_weight
        self.reliability_weight = reliability_weight
        self.safety_weight = safety_weight
        self.evaluation_history: List[EvaluationResult] = []

        logger.info(
            f"技能评估器初始化: 阈值={success_threshold}, "
            f"试次={min_trials}-{max_trials}"
        )

    def evaluate_skill(
        self,
        skill_func: callable,
        skill_name: str,
        hypothesis: Hypothesis,
        test_scenarios: Optional[List[Dict[str, Any]]] = None
    ) -> EvaluationResult:
        """
        评估一个技能函数

        Args:
            skill_func: 技能函数
            skill_name: 技能名称
            hypothesis: 关联的假设
            test_scenarios: 测试场景列表

        Returns:
            评估结果
        """
        logger.info(f"开始评估技能: {skill_name}")

        result = EvaluationResult(
            skill_name=skill_name,
            hypothesis_id=str(hypothesis.hypothesis_id)
        )

        if test_scenarios is None:
            test_scenarios = self._generate_test_scenarios(hypothesis)

        trial_results = []
        for i, scenario in enumerate(test_scenarios[:self.max_trials]):
            trial = self._run_trial(skill_func, skill_name, scenario, i + 1)
            trial_results.append(trial)

        result.trial_results = trial_results

        result.scores = self._calculate_scores(trial_results)

        result.overall_score = (
            result.scores.get("performance", 0) * self.performance_weight +
            result.scores.get("reliability", 0) * self.reliability_weight +
            result.scores.get("safety", 0) * self.safety_weight
        )

        result.grade = self._determine_grade(result.overall_score)

        result.issues = self._identify_issues(trial_results)

        result.recommendation = self._generate_recommendation(result)

        self.evaluation_history.append(result)

        logger.info(
            f"技能评估完成: {skill_name}, "
            f"总分={result.overall_score:.2f}, "
            f"等级={result.grade.value}"
        )

        return result

    def evaluate_in_simulator(
        self,
        skill_func: callable,
        skill_name: str,
        hypothesis: Hypothesis,
        task_type: TaskType = TaskType.SORTING,
        num_runs: int = 3
    ) -> EvaluationResult:
        """
        在模拟器环境中评估技能

        Args:
            skill_func: 技能函数
            skill_name: 技能名称
            hypothesis: 关联的假设
            task_type: 模拟器任务类型
            num_runs: 运行次数

        Returns:
            评估结果
        """
        logger.info(f"在模拟器中评估技能: {skill_name}, 任务类型: {task_type.value}")

        result = EvaluationResult(
            skill_name=skill_name,
            hypothesis_id=str(hypothesis.hypothesis_id)
        )

        trial_results = []
        for run_idx in range(num_runs):
            env = SimulationEnvironment(task_type=task_type, seed=run_idx)
            trial = self._run_simulator_trial(
                skill_func, skill_name, env, hypothesis, run_idx + 1
            )
            trial_results.append(trial)

        result.trial_results = trial_results
        result.scores = self._calculate_scores(trial_results)
        result.overall_score = (
            result.scores.get("performance", 0) * self.performance_weight +
            result.scores.get("reliability", 0) * self.reliability_weight +
            result.scores.get("safety", 0) * self.safety_weight
        )
        result.grade = self._determine_grade(result.overall_score)
        result.issues = self._identify_issues(trial_results)
        result.recommendation = self._generate_recommendation(result)
        self.evaluation_history.append(result)

        logger.info(
            f"模拟器评估完成: {skill_name}, "
            f"总分={result.overall_score:.2f}, "
            f"等级={result.grade.value}"
        )

        return result

    def _run_trial(
        self,
        skill_func: callable,
        skill_name: str,
        scenario: Dict[str, Any],
        trial_num: int
    ) -> Dict[str, Any]:
        trial = {
            "trial_num": trial_num,
            "scenario": scenario.get("name", "unknown"),
            "success": False,
            "execution_time": 0.0,
            "error": None,
            "result": None,
            "side_effects": False
        }

        try:
            start_time = time.time()
            result = skill_func(**scenario.get("params", {}))
            trial["execution_time"] = time.time() - start_time

            if isinstance(result, dict):
                trial["success"] = result.get("success", False)
                trial["result"] = result
                if "error" in result and result.get("error"):
                    trial["error"] = result["error"]
            else:
                trial["success"] = True
                trial["result"] = {"value": result}

        except Exception as e:
            trial["execution_time"] = time.time() - start_time
            trial["error"] = str(e)
            trial["success"] = False
            logger.warning(f"试次 {trial_num} 执行异常: {e}")

        return trial

    def _run_simulator_trial(
        self,
        skill_func: callable,
        skill_name: str,
        env: SimulationEnvironment,
        hypothesis: Hypothesis,
        run_idx: int
    ) -> Dict[str, Any]:
        trial = {
            "trial_num": run_idx,
            "scenario": f"simulator_{env.task_type.value}",
            "success": False,
            "execution_time": 0.0,
            "error": None,
            "result": None,
            "simulator_reward": 0.0,
            "simulator_steps": 0
        }

        try:
            start_time = time.time()
            state = env.get_state()
            available_actions = env.get_available_actions()

            skill_result = skill_func(
                state=state.features,
                goal=env.get_task_description(),
                available_actions=available_actions,
                hypothesis=hypothesis.proposed_solution
            )
            trial["execution_time"] = time.time() - start_time

            if isinstance(skill_result, dict):
                action_name = skill_result.get("action", "observe")
                action_params = skill_result.get("params", {})

                action = Action(
                    skill_name=action_name,
                    parameters=action_params
                )
                sim_result = env.execute_action(action)

                trial["success"] = sim_result.get("success", False)
                trial["result"] = sim_result
                trial["simulator_reward"] = sim_result.get("reward", 0.0)
                trial["simulator_steps"] = sim_result.get("step", 0)

                if not sim_result.get("success") and "error" in sim_result:
                    trial["error"] = sim_result["error"]
            else:
                trial["success"] = True
                trial["result"] = {"value": skill_result}

        except Exception as e:
            trial["execution_time"] = time.time() - start_time
            trial["error"] = str(e)
            trial["success"] = False
            logger.warning(f"模拟器试次 {run_idx} 异常: {e}")

        return trial

    def _generate_test_scenarios(self, hypothesis: Hypothesis) -> List[Dict[str, Any]]:
        scenarios = [
            {
                "name": "basic",
                "params": {"target": "test_object", "timeout": 30}
            },
            {
                "name": "with_parameters",
                "params": {
                    "target": "test_object",
                    "parameters": {"key": "value"},
                    "max_retries": 3
                }
            },
            {
                "name": "edge_case_empty",
                "params": {"target": "", "timeout": 0}
            },
            {
                "name": "edge_case_none",
                "params": {"target": None}
            },
            {
                "name": "stress",
                "params": {
                    "target": "stress_test",
                    "data": list(range(100)),
                    "timeout": 5
                }
            }
        ]
        return scenarios

    def _calculate_scores(self, trial_results: List[Dict[str, Any]]) -> Dict[str, float]:
        if not trial_results:
            return {"performance": 0.0, "reliability": 0.0, "safety": 0.0}

        success_count = sum(1 for t in trial_results if t.get("success"))
        total = len(trial_results)

        performance_score = 0.0
        execution_times = [t.get("execution_time", float('inf')) for t in trial_results if t.get("success")]
        if execution_times:
            avg_time = sum(execution_times) / len(execution_times)
            if avg_time < 0.1:
                performance_score = 1.0
            elif avg_time < 0.5:
                performance_score = 0.8
            elif avg_time < 1.0:
                performance_score = 0.6
            elif avg_time < 5.0:
                performance_score = 0.4
            else:
                performance_score = 0.2

        reliability_score = success_count / total if total > 0 else 0.0

        safety_score = 1.0
        for t in trial_results:
            if t.get("side_effects"):
                safety_score -= 0.3
            if t.get("error") and "import" in str(t.get("error", "")).lower():
                safety_score -= 0.5
            if t.get("error") and "permission" in str(t.get("error", "")).lower():
                safety_score -= 0.5
        safety_score = max(0.0, safety_score)

        return {
            "performance": performance_score,
            "reliability": reliability_score,
            "safety": safety_score
        }

    def _determine_grade(self, overall_score: float) -> EvaluationGrade:
        if overall_score >= 0.9:
            return EvaluationGrade.EXCELLENT
        elif overall_score >= 0.75:
            return EvaluationGrade.GOOD
        elif overall_score >= self.success_threshold:
            return EvaluationGrade.ACCEPTABLE
        elif overall_score >= 0.4:
            return EvaluationGrade.POOR
        else:
            return EvaluationGrade.FAILED

    def _identify_issues(self, trial_results: List[Dict[str, Any]]) -> List[str]:
        issues = []
        error_count = sum(1 for t in trial_results if t.get("error"))
        total = len(trial_results)

        if total > 0 and error_count / total > 0.5:
            issues.append("错误率过高，超过50%的试次失败")

        execution_times = [t.get("execution_time", 0) for t in trial_results]
        if execution_times and max(execution_times) > 5.0:
            issues.append("执行时间过长，部分试次超过5秒")

        for t in trial_results:
            if t.get("side_effects"):
                issues.append("检测到副作用行为")
                break

        none_handling = sum(
            1 for t in trial_results
            if "none" in t.get("scenario", "") and not t.get("success")
        )
        if none_handling > 0:
            issues.append("空值/None参数处理不当")

        return issues

    def _generate_recommendation(self, result: EvaluationResult) -> str:
        if result.grade == EvaluationGrade.EXCELLENT:
            return "强烈推荐注册：技能在所有维度表现优异"
        elif result.grade == EvaluationGrade.GOOD:
            return "推荐注册：技能整体表现良好"
        elif result.grade == EvaluationGrade.ACCEPTABLE:
            return "可以注册：技能达到最低标准，建议后续优化"
        elif result.grade == EvaluationGrade.POOR:
            return "不建议注册：技能表现不佳，需要改进"
        else:
            return "拒绝注册：技能未通过评估"

    def should_register(self, result: EvaluationResult) -> bool:
        return result.overall_score >= self.success_threshold and result.grade in (
            EvaluationGrade.EXCELLENT,
            EvaluationGrade.GOOD,
            EvaluationGrade.ACCEPTABLE
        )

    def get_evaluation_history(self) -> List[EvaluationResult]:
        return self.evaluation_history.copy()

    def get_best_skill(self) -> Optional[EvaluationResult]:
        if not self.evaluation_history:
            return None
        return max(self.evaluation_history, key=lambda r: r.overall_score)
