"""
增强版Outer Loop实现
实现完整的沙盒验证、技能蒸馏和自我写入流程
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from uuid import uuid4

from ..foundation.schemas import State, Action, Hypothesis, ExecutionLog
from ..core.exceptions import SandboxException, SkillException
from ..core.unified_memory import UnifiedMemorySystem
from ..core.unified_executor import UnifiedSkillExecutor
from ..skills.self_writer import SkillSelfWriter, CodeSafetyChecker
from ..skills.evaluator import SkillEvaluator, EvaluationResult, EvaluationGrade
from ..sandbox.environment import SimulationEnvironment, TaskType
from ..sandbox.simulator import SimulationSandboxImpl
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class OuterLoopResult:
    def __init__(self):
        self.hypotheses_tested: int = 0
        self.hypotheses_distilled: int = 0
        self.hypotheses_rejected: int = 0
        self.skills_registered: List[str] = []
        self.evaluation_results: List[EvaluationResult] = []
        self.simulator_results: List[Dict[str, Any]] = []
        self.errors: List[str] = []
        self.total_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hypotheses_tested": self.hypotheses_tested,
            "hypotheses_distilled": self.hypotheses_distilled,
            "hypotheses_rejected": self.hypotheses_rejected,
            "skills_registered": self.skills_registered,
            "evaluation_count": len(self.evaluation_results),
            "simulator_count": len(self.simulator_results),
            "errors": self.errors,
            "total_time": self.total_time
        }


class EnhancedOuterLoop:
    """
    增强版Outer Loop
    完整实现：假设验证 → 模拟器试错 → 技能生成 → 安全评估 → 技能注册
    """

    def __init__(
        self,
        memory_manager: UnifiedMemorySystem,
        skill_executor: UnifiedSkillExecutor,
        llm_provider: Optional[LLMProvider] = None,
        vector_db: Optional[Any] = None,
        success_threshold: float = 0.7,
        max_sim_trials: int = 3
    ):
        self.memory_manager = memory_manager
        self.skill_executor = skill_executor
        self.llm_provider = llm_provider
        self.vector_db = vector_db

        self.self_writer = SkillSelfWriter(llm_provider)
        self.evaluator = SkillEvaluator(success_threshold=success_threshold)
        self.safety_checker = CodeSafetyChecker()

        self.success_threshold = success_threshold
        self.max_sim_trials = max_sim_trials

        self._result: Optional[OuterLoopResult] = None

        logger.info("增强版Outer Loop初始化完成")

    def run(
        self,
        hypotheses: Optional[List[Hypothesis]] = None,
        task_type: TaskType = TaskType.SORTING
    ) -> OuterLoopResult:
        """
        运行Outer Loop完整流程

        Args:
            hypotheses: 待验证的假设列表（None则从内存中获取PENDING假设）
            task_type: 模拟器任务类型

        Returns:
            Outer Loop运行结果
        """
        import time
        start_time = time.time()

        result = OuterLoopResult()
        self._result = result

        logger.info("=" * 60)
        logger.info("Outer Loop 开始运行")
        logger.info("=" * 60)

        if hypotheses is None:
            hypotheses = self.memory_manager.retrieve_hypotheses("PENDING")

        if not hypotheses:
            logger.info("没有待验证的假设，Outer Loop结束")
            result.total_time = time.time() - start_time
            return result

        logger.info(f"获取到 {len(hypotheses)} 个待验证假设")

        for hypothesis in hypotheses:
            try:
                self._process_hypothesis(hypothesis, task_type, result)
            except Exception as e:
                error_msg = f"处理假设 {hypothesis.hypothesis_id} 时出错: {e}"
                logger.error(error_msg)
                result.errors.append(error_msg)
                self._update_hypothesis_status(hypothesis, "ERROR")

        result.total_time = time.time() - start_time

        logger.info("=" * 60)
        logger.info(f"Outer Loop 运行完成")
        logger.info(f"  测试假设: {result.hypotheses_tested}")
        logger.info(f"  蒸馏成功: {result.hypotheses_distilled}")
        logger.info(f"  拒绝假设: {result.hypotheses_rejected}")
        logger.info(f"  注册技能: {result.skills_registered}")
        logger.info(f"  总耗时: {result.total_time:.2f}s")
        logger.info("=" * 60)

        return result

    def _process_hypothesis(
        self,
        hypothesis: Hypothesis,
        task_type: TaskType,
        result: OuterLoopResult
    ):
        logger.info(f"\n--- 处理假设: {hypothesis.hypothesis_id} ---")
        logger.info(f"  问题: {hypothesis.problem_statement}")
        logger.info(f"  方案: {hypothesis.proposed_solution}")

        result.hypotheses_tested += 1
        self._update_hypothesis_status(hypothesis, "TESTING")

        sim_success = self._validate_in_simulator(hypothesis, task_type)
        result.simulator_results.append({
            "hypothesis_id": str(hypothesis.hypothesis_id),
            "sim_success": sim_success
        })

        skill_name, skill_code, gen_meta = self.self_writer.generate_skill(
            hypothesis, use_llm=True
        )

        if not skill_name or not skill_code:
            logger.warning(f"技能代码生成失败，拒绝假设")
            result.hypotheses_rejected += 1
            self._update_hypothesis_status(hypothesis, "REJECTED")
            return

        eval_result = self._evaluate_skill_code(
            skill_name, skill_code, hypothesis, task_type
        )
        result.evaluation_results.append(eval_result)

        if self.evaluator.should_register(eval_result):
            registered = self._register_validated_skill(
                skill_name, skill_code, hypothesis, eval_result
            )
            if registered:
                result.hypotheses_distilled += 1
                result.skills_registered.append(skill_name)
                self._update_hypothesis_status(hypothesis, "DISTILLED")
                self._store_success_to_vector_db(hypothesis, eval_result)
                logger.info(f"假设验证通过，技能已注册: {skill_name}")
            else:
                result.hypotheses_rejected += 1
                self._update_hypothesis_status(hypothesis, "REJECTED")
                logger.warning(f"技能注册失败: {skill_name}")
        else:
            result.hypotheses_rejected += 1
            self._update_hypothesis_status(hypothesis, "REJECTED")
            logger.info(
                f"假设未通过评估 (分数: {eval_result.overall_score:.2f}), "
                f"等级: {eval_result.grade.value}"
            )

    def _validate_in_simulator(
        self,
        hypothesis: Hypothesis,
        task_type: TaskType
    ) -> bool:
        logger.info("  [模拟器验证] 开始沙盒试错...")

        success_count = 0
        for trial_idx in range(self.max_sim_trials):
            env = SimulationEnvironment(task_type=task_type, seed=trial_idx)
            state = env.get_state()

            try:
                action = self._hypothesis_to_action(hypothesis, state)
                sim_result = env.execute_action(action)

                if sim_result.get("success", False):
                    success_count += 1

                logger.info(
                    f"    试次 {trial_idx + 1}/{self.max_sim_trials}: "
                    f"{'成功' if sim_result.get('success') else '失败'}"
                )
            except Exception as e:
                logger.warning(f"    试次 {trial_idx + 1} 异常: {e}")

        success_rate = success_count / self.max_sim_trials if self.max_sim_trials > 0 else 0
        passed = success_rate >= self.success_threshold

        logger.info(
            f"  [模拟器验证] 结果: {success_count}/{self.max_sim_trials} "
            f"({success_rate:.0%}) - {'通过' if passed else '未通过'}"
        )

        return passed

    def _hypothesis_to_action(self, hypothesis: Hypothesis, state: State) -> Action:
        solution = hypothesis.proposed_solution.lower()
        features = state.features

        if "grab" in solution or "抓取" in solution:
            objects = features.get("objects", {})
            target_id = next(iter(objects), "obj_0")
            return Action(
                skill_name="grab",
                parameters={"target_id": target_id}
            )
        elif "move" in solution or "移动" in solution:
            return Action(
                skill_name="move",
                parameters={"destination": {"x": 1.0, "y": 0.0, "z": 0.0}}
            )
        elif "observe" in solution or "观察" in solution:
            return Action(
                skill_name="observe",
                parameters={"target": "all"}
            )
        elif "sort" in solution or "分类" in solution:
            objects = features.get("objects", {})
            target_id = next(
                (oid for oid, obj in objects.items()
                 if not obj.get("attributes", {}).get("sorted", False)),
                "obj_0"
            )
            color = objects.get(target_id, {}).get("attributes", {}).get("target_zone", "red")
            return Action(
                skill_name="sort",
                parameters={"target_id": target_id, "zone": color}
            )
        elif "assemble" in solution or "组装" in solution:
            objects = features.get("objects", {})
            target_id = next(
                (oid for oid, obj in objects.items()
                 if not obj.get("attributes", {}).get("assembled", False)),
                "part_0"
            )
            return Action(
                skill_name="assemble",
                parameters={"part_id": target_id}
            )
        else:
            return Action(
                skill_name="observe",
                parameters={"target": "all"}
            )

    def _evaluate_skill_code(
        self,
        skill_name: str,
        skill_code: str,
        hypothesis: Hypothesis,
        task_type: TaskType
    ) -> EvaluationResult:
        logger.info(f"  [技能评估] 评估: {skill_name}")

        try:
            restricted_globals = {
                "__builtins__": {
                    "print": print, "len": len, "range": range,
                    "str": str, "int": int, "float": float, "bool": bool,
                    "list": list, "dict": dict, "tuple": tuple, "set": set,
                    "min": min, "max": max, "abs": abs, "sum": sum,
                    "True": True, "False": False, "None": None,
                    "ValueError": ValueError, "TypeError": TypeError,
                    "KeyError": KeyError, "Exception": Exception,
                }
            }
            local_vars = {}
            exec(skill_code, restricted_globals, local_vars)
            skill_func = local_vars.get("skill_func")

            if not skill_func:
                logger.warning("  代码中未找到 skill_func")
                return EvaluationResult(
                    skill_name=skill_name,
                    hypothesis_id=str(hypothesis.hypothesis_id),
                    grade=EvaluationGrade.FAILED,
                    overall_score=0.0,
                    issues=["代码中未定义 skill_func"]
                )

            eval_result = self.evaluator.evaluate_skill(
                skill_func=skill_func,
                skill_name=skill_name,
                hypothesis=hypothesis
            )

            logger.info(
                f"  [技能评估] 结果: 分数={eval_result.overall_score:.2f}, "
                f"等级={eval_result.grade.value}"
            )

            return eval_result

        except Exception as e:
            logger.error(f"  [技能评估] 评估异常: {e}")
            return EvaluationResult(
                skill_name=skill_name,
                hypothesis_id=str(hypothesis.hypothesis_id),
                grade=EvaluationGrade.FAILED,
                overall_score=0.0,
                issues=[f"评估异常: {str(e)}"]
            )

    def _register_validated_skill(
        self,
        skill_name: str,
        skill_code: str,
        hypothesis: Hypothesis,
        eval_result: EvaluationResult
    ) -> bool:
        schema_doc = (
            f"自动生成技能 | 问题: {hypothesis.problem_statement} | "
            f"方案: {hypothesis.proposed_solution} | "
            f"评估: {eval_result.grade.value} ({eval_result.overall_score:.2f})"
        )

        return self.self_writer.register_skill(
            skill_name=skill_name,
            code=skill_code,
            schema_doc=schema_doc,
            skill_registry_target=self.skill_executor._ensure_registry() if hasattr(self.skill_executor, '_ensure_registry') else self.skill_executor
        )

    def _update_hypothesis_status(self, hypothesis: Hypothesis, status: str):
        try:
            self.memory_manager.update_hypothesis_status(
                str(hypothesis.hypothesis_id), status
            )
            if self.vector_db:
                self.vector_db.update_hypothesis_status(
                    str(hypothesis.hypothesis_id), status
                )
        except Exception as e:
            logger.warning(f"更新假设状态失败: {e}")

    def _store_success_to_vector_db(
        self,
        hypothesis: Hypothesis,
        eval_result: EvaluationResult
    ):
        if not self.vector_db:
            return

        try:
            success_log = ExecutionLog(
                pre_state=State(features={"hypothesis_validation": True}),
                action=Action(
                    skill_name="outer_loop_validation",
                    parameters={"hypothesis_id": str(hypothesis.hypothesis_id)}
                ),
                expected_outcome=hypothesis.expected_improvement,
                actual_feedback={
                    "grade": eval_result.grade.value,
                    "score": eval_result.overall_score,
                    "skill_name": eval_result.skill_name
                },
                post_state=State(features={"validated": True}),
                success=True,
                error_delta=None
            )
            self.vector_db.store_success_case(success_log)
            logger.info("成功案例已存储到向量数据库")
        except Exception as e:
            logger.warning(f"存储成功案例到向量数据库失败: {e}")

    def get_result(self) -> Optional[OuterLoopResult]:
        return self._result


class LearningStrategySelector:
    """
    学习策略选择器 - 基于规则
    
    根据任务类型选择合适的学习策略：
    - API_CALL: OFFICIAL_DOCS (官方文档)
    - WORKFLOW: COMMUNITY_GUIDES (社区指南)
    - NEW_TECHNOLOGY: BROWSER_SEARCH (浏览器搜索)
    - UI_INTERACTION: VISUAL_LEARNING (视觉学习)
    """
    
    STRATEGY_RULES = [
        {
            "condition": lambda task_type: task_type == "API_CALL",
            "strategy": "OFFICIAL_DOCS",
            "reason": "API 调用需要官方文档保证准确性"
        },
        {
            "condition": lambda task_type: task_type == "WORKFLOW",
            "strategy": "COMMUNITY_GUIDES",
            "reason": "业务流程需要社区实践经验"
        },
        {
            "condition": lambda task_type: task_type == "NEW_TECHNOLOGY",
            "strategy": "BROWSER_SEARCH",
            "reason": "新技术需要搜索最新信息"
        },
        {
            "condition": lambda task_type: task_type == "UI_INTERACTION",
            "strategy": "VISUAL_LEARNING",
            "reason": "UI 交互适合视觉学习"
        }
    ]
    
    DEFAULT_STRATEGY = "BROWSER_SEARCH"
    
    def __init__(self):
        logger.info("学习策略选择器初始化完成")
    
    async def select(
        self, 
        task_type: str,
        capability_gap: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        选择学习策略
        
        Args:
            task_type: 任务类型
            capability_gap: 能力缺口信息（可选）
        
        Returns:
            str: 推荐的学习策略
        """
        for rule in self.STRATEGY_RULES:
            if rule["condition"](task_type):
                strategy = rule["strategy"]
                reason = rule["reason"]
                logger.info(f"选择策略：{strategy} - {reason}")
                return strategy
        
        # 默认策略
        logger.info(f"使用默认策略：{self.DEFAULT_STRATEGY}")
        return self.DEFAULT_STRATEGY
    
    def get_strategy_info(self, strategy: str) -> Dict[str, Any]:
        """
        获取策略详细信息
        
        Args:
            strategy: 策略名称
        
        Returns:
            Dict[str, Any]: 策略信息
        """
        strategy_details = {
            "OFFICIAL_DOCS": {
                "name": "官方文档",
                "description": "查阅官方 API 文档和技术规格",
                "sources": ["官方文档网站", "API 参考手册"],
                "best_for": ["API 调用", "技术规格查询"]
            },
            "COMMUNITY_GUIDES": {
                "name": "社区指南",
                "description": "学习社区最佳实践和经验分享",
                "sources": ["GitHub Issues", "Stack Overflow", "技术博客"],
                "best_for": ["业务流程", "常见问题解决"]
            },
            "BROWSER_SEARCH": {
                "name": "浏览器搜索",
                "description": "使用搜索引擎获取最新信息",
                "sources": ["Google", "Bing", "专业论坛"],
                "best_for": ["新技术", "未知领域"]
            },
            "VISUAL_LEARNING": {
                "name": "视觉学习",
                "description": "通过截图、视频等视觉材料学习",
                "sources": ["UI 截图", "操作录屏", "教程视频"],
                "best_for": ["UI 交互", "操作流程"]
            }
        }
        
        return strategy_details.get(strategy, {
            "name": strategy,
            "description": "未知策略",
            "sources": [],
            "best_for": []
        })


class StrategyEffectivenessTracker:
    """
    策略效果追踪器（第一阶段预留）
    
    记录每次学习策略的使用情况，为第二阶段数据驱动优化做准备
    """
    
    def __init__(self, memory: Optional[UnifiedMemorySystem] = None):
        self.memory = memory
        self.strategy_records: List[Dict[str, Any]] = []
        logger.info("策略效果追踪器初始化完成（第一阶段预留）")
    
    async def record_strategy(
        self,
        task_type: str,
        strategy: str,
        learning_outcome: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        记录策略使用
        
        Args:
            task_type: 任务类型
            strategy: 使用的策略
            learning_outcome: 学习效果 (0-1)
            metadata: 额外元数据
        """
        record = {
            "task_type": task_type,
            "strategy": strategy,
            "timestamp": datetime.now().isoformat(),
            "learning_outcome": learning_outcome,
            "metadata": metadata or {}
        }
        
        self.strategy_records.append(record)
        
        # 如果提供了记忆系统，持久化存储
        if self.memory and hasattr(self.memory, 'store_strategy_record'):
            try:
                await self.memory.store_strategy_record(record)
            except Exception as e:
                logger.warning(f"存储策略记录到记忆系统时出错：{e}")
        
        logger.debug(
            f"记录策略使用：任务类型={task_type}, 策略={strategy}, "
            f"学习效果={learning_outcome:.2f}"
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取策略使用统计
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        if not self.strategy_records:
            return {
                "total_records": 0,
                "strategy_usage": {},
                "average_outcome": 0.0
            }
        
        # 按策略分组统计
        strategy_stats = {}
        for record in self.strategy_records:
            strategy = record["strategy"]
            if strategy not in strategy_stats:
                strategy_stats[strategy] = {
                    "count": 0,
                    "total_outcome": 0.0
                }
            
            strategy_stats[strategy]["count"] += 1
            strategy_stats[strategy]["total_outcome"] += record.get("learning_outcome", 0.0)
        
        # 计算平均值
        for strategy in strategy_stats:
            count = strategy_stats[strategy]["count"]
            total = strategy_stats[strategy]["total_outcome"]
            strategy_stats[strategy]["average_outcome"] = total / count if count > 0 else 0.0
        
        total_outcome = sum(r.get("learning_outcome", 0.0) for r in self.strategy_records)
        avg_outcome = total_outcome / len(self.strategy_records) if self.strategy_records else 0.0
        
        return {
            "total_records": len(self.strategy_records),
            "strategy_usage": strategy_stats,
            "average_outcome": avg_outcome
        }
