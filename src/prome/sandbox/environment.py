"""
Python模拟器环境
提供真实的任务场景供Outer Loop进行沙盒试错
"""
import random
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from uuid import uuid4

from ..foundation.schemas import State, Action, ExecutionLog

logger = logging.getLogger(__name__)


class TaskType(Enum):
    SORTING = "sorting"
    NAVIGATION = "navigation"
    ASSEMBLY = "assembly"
    DATA_PROCESSING = "data_processing"
    OBJECT_MANIPULATION = "object_manipulation"
    WEB_LEARNING = "web_learning"


@dataclass
class SimObject:
    obj_id: str
    obj_type: str
    position: Dict[str, float] = field(default_factory=lambda: {"x": 0.0, "y": 0.0, "z": 0.0})
    attributes: Dict[str, Any] = field(default_factory=dict)
    state: str = "idle"


@dataclass
class TaskGoal:
    task_type: TaskType
    description: str
    success_criteria: Dict[str, Any]
    max_steps: int = 20
    reward_threshold: float = 0.8


class SimulationEnvironment:
    """
    真实的Python模拟器环境
    支持多种任务场景，提供状态转换和奖励计算
    """

    def __init__(self, task_type: TaskType = TaskType.SORTING, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

        self.task_type = task_type
        self.objects: Dict[str, SimObject] = {}
        self.agent_position: Dict[str, float] = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.step_count: int = 0
        self.max_steps: int = 20
        self.done: bool = False
        self.total_reward: float = 0.0
        self.goal: Optional[TaskGoal] = None
        self.action_history: List[Dict[str, Any]] = []
        self._setup_task(task_type)

        logger.info(f"模拟器环境初始化完成，任务类型: {task_type.value}")

    def _setup_task(self, task_type: TaskType):
        if task_type == TaskType.SORTING:
            self._setup_sorting_task()
        elif task_type == TaskType.NAVIGATION:
            self._setup_navigation_task()
        elif task_type == TaskType.ASSEMBLY:
            self._setup_assembly_task()
        elif task_type == TaskType.DATA_PROCESSING:
            self._setup_data_processing_task()
        elif task_type == TaskType.OBJECT_MANIPULATION:
            self._setup_object_manipulation_task()
        elif task_type == TaskType.WEB_LEARNING:
            self._setup_web_learning_task()

    def _setup_sorting_task(self):
        colors = ["red", "blue", "green", "yellow"]
        for i, color in enumerate(colors):
            obj = SimObject(
                obj_id=f"obj_{i}",
                obj_type="block",
                position={"x": float(i), "y": 0.0, "z": 0.0},
                attributes={"color": color, "sorted": False, "target_zone": color}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.SORTING,
            description="将所有方块按颜色分类到对应区域",
            success_criteria={"all_sorted": True},
            max_steps=20,
            reward_threshold=0.8
        )
        self.max_steps = 20

    def _setup_navigation_task(self):
        waypoints = [
            {"x": 1.0, "y": 0.0, "z": 0.0},
            {"x": 2.0, "y": 0.0, "z": 1.0},
            {"x": 3.0, "y": 0.0, "z": 0.0},
            {"x": 4.0, "y": 0.0, "z": 1.0},
        ]
        for i, wp in enumerate(waypoints):
            obj = SimObject(
                obj_id=f"waypoint_{i}",
                obj_type="waypoint",
                position=wp,
                attributes={"visited": False, "order": i}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.NAVIGATION,
            description="按顺序访问所有路径点",
            success_criteria={"all_visited": True},
            max_steps=15,
            reward_threshold=0.8
        )
        self.max_steps = 15

    def _setup_assembly_task(self):
        parts = ["base", "pillar", "beam", "roof"]
        for i, part in enumerate(parts):
            obj = SimObject(
                obj_id=f"part_{i}",
                obj_type="assembly_part",
                position={"x": float(i) * 2, "y": 0.0, "z": 0.0},
                attributes={"part_name": part, "assembled": False, "assembly_order": i}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.ASSEMBLY,
            description="按顺序组装所有零件",
            success_criteria={"all_assembled": True},
            max_steps=10,
            reward_threshold=0.8
        )
        self.max_steps = 10

    def _setup_data_processing_task(self):
        datasets = ["raw_data_1", "raw_data_2", "raw_data_3"]
        for i, ds in enumerate(datasets):
            obj = SimObject(
                obj_id=f"dataset_{i}",
                obj_type="dataset",
                position={"x": 0.0, "y": 0.0, "z": 0.0},
                attributes={"name": ds, "processed": False, "quality": random.uniform(0.3, 0.9)}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.DATA_PROCESSING,
            description="处理所有数据集并提升质量到0.8以上",
            success_criteria={"all_processed": True, "min_quality": 0.8},
            max_steps=12,
            reward_threshold=0.8
        )
        self.max_steps = 12

    def _setup_object_manipulation_task(self):
        targets = ["cup", "plate", "bottle"]
        for i, target in enumerate(targets):
            obj = SimObject(
                obj_id=f"target_{i}",
                obj_type="manipulation_target",
                position={"x": float(i), "y": 0.5, "z": 0.0},
                attributes={"name": target, "grasped": False, "placed": False}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.OBJECT_MANIPULATION,
            description="抓取并放置所有目标物体",
            success_criteria={"all_placed": True},
            max_steps=15,
            reward_threshold=0.8
        )
        self.max_steps = 15

    def _setup_web_learning_task(self):
        pages = ["search_page", "tutorial_page_1", "tutorial_page_2"]
        for i, page in enumerate(pages):
            obj = SimObject(
                obj_id=f"page_{i}",
                obj_type="web_page",
                position={"x": float(i), "y": 0.0, "z": 0.0},
                attributes={"name": page, "visited": False, "content_extracted": False}
            )
            self.objects[obj.obj_id] = obj

        self.goal = TaskGoal(
            task_type=TaskType.WEB_LEARNING,
            description="浏览网页并学习游戏教程",
            success_criteria={"all_visited": True, "content_extracted": True},
            max_steps=10,
            reward_threshold=0.6
        )
        self.max_steps = 10

    def execute_action(self, action: Action) -> Dict[str, Any]:
        if self.done:
            return {"success": False, "error": "环境已结束", "reward": 0.0}

        self.step_count += 1
        skill_name = action.skill_name
        params = action.parameters

        result = self._dispatch_action(skill_name, params)

        self.action_history.append({
            "step": self.step_count,
            "skill": skill_name,
            "params": params,
            "result": result,
            "timestamp": datetime.utcnow().isoformat()
        })

        reward = self._calculate_reward()
        self.total_reward += reward
        result["reward"] = reward
        result["step"] = self.step_count
        result["total_reward"] = self.total_reward

        if self.step_count >= self.max_steps:
            self.done = True
            result["done"] = True
            result["done_reason"] = "max_steps_reached"
        elif self._check_success():
            self.done = True
            result["done"] = True
            result["done_reason"] = "goal_achieved"

        return result

    def _dispatch_action(self, skill_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        dispatch = {
            "grab": self._action_grab,
            "move": self._action_move,
            "place": self._action_place,
            "observe": self._action_observe,
            "analyze": self._action_analyze,
            "sort": self._action_sort,
            "assemble": self._action_assemble,
            "process_data": self._action_process_data,
            "navigate": self._action_navigate,
        }
        handler = dispatch.get(skill_name)
        if handler:
            return handler(params)
        return {"success": False, "error": f"未知动作: {skill_name}"}

    def _action_grab(self, params: Dict[str, Any]) -> Dict[str, Any]:
        target_id = params.get("target_id", "")
        obj = self.objects.get(target_id)
        if not obj:
            return {"success": False, "error": f"目标不存在: {target_id}"}

        if obj.state == "grasped":
            return {"success": False, "error": f"目标已被抓取: {target_id}"}

        dist = self._distance(self.agent_position, obj.position)
        if dist > 2.0:
            return {"success": False, "error": f"目标太远(距离:{dist:.1f})，需要先移动"}

        obj.state = "grasped"
        if "grasped" in obj.attributes:
            obj.attributes["grasped"] = True
        return {"success": True, "message": f"成功抓取: {target_id}", "object": target_id}

    def _action_move(self, params: Dict[str, Any]) -> Dict[str, Any]:
        destination = params.get("destination", {})
        if isinstance(destination, str):
            parts = destination.split(",")
            try:
                destination = {"x": float(parts[0]), "y": float(parts[1]), "z": float(parts[2]) if len(parts) > 2 else 0.0}
            except (ValueError, IndexError):
                return {"success": False, "error": "无效的目标坐标格式"}

        if not isinstance(destination, dict) or "x" not in destination:
            return {"success": False, "error": "缺少目标坐标"}

        self.agent_position = {
            "x": float(destination.get("x", 0)),
            "y": float(destination.get("y", 0)),
            "z": float(destination.get("z", 0))
        }
        return {"success": True, "message": f"移动到: {self.agent_position}", "position": self.agent_position}

    def _action_place(self, params: Dict[str, Any]) -> Dict[str, Any]:
        target_id = params.get("target_id", "")
        obj = self.objects.get(target_id)
        if not obj:
            return {"success": False, "error": f"目标不存在: {target_id}"}

        if obj.state != "grasped":
            return {"success": False, "error": f"目标未被抓取: {target_id}"}

        obj.state = "placed"
        obj.position = self.agent_position.copy()
        if "placed" in obj.attributes:
            obj.attributes["placed"] = True
        if "sorted" in obj.attributes:
            zone = obj.attributes.get("target_zone", "")
            pos_key = "x"
            zone_positions = {"red": 0, "blue": 1, "green": 2, "yellow": 3}
            if zone in zone_positions:
                obj.attributes["sorted"] = abs(obj.position.get(pos_key, -1) - zone_positions[zone]) < 1.5
        return {"success": True, "message": f"成功放置: {target_id}", "object": target_id}

    def _action_observe(self, params: Dict[str, Any]) -> Dict[str, Any]:
        target = params.get("target", "all")
        if target == "all":
            observations = {}
            for oid, obj in self.objects.items():
                observations[oid] = {
                    "type": obj.obj_type,
                    "position": obj.position,
                    "state": obj.state,
                    "attributes": obj.attributes
                }
            return {
                "success": True,
                "message": "观察所有对象",
                "observations": observations,
                "agent_position": self.agent_position
            }
        obj = self.objects.get(target)
        if obj:
            return {
                "success": True,
                "message": f"观察: {target}",
                "observation": {
                    "type": obj.obj_type,
                    "position": obj.position,
                    "state": obj.state,
                    "attributes": obj.attributes
                }
            }
        return {"success": False, "error": f"目标不存在: {target}"}

    def _action_analyze(self, params: Dict[str, Any]) -> Dict[str, Any]:
        target_id = params.get("target_id", "")
        obj = self.objects.get(target_id)
        if not obj:
            return {"success": False, "error": f"目标不存在: {target_id}"}
        return {
            "success": True,
            "message": f"分析完成: {target_id}",
            "analysis": {
                "type": obj.obj_type,
                "state": obj.state,
                "attributes": obj.attributes,
                "distance": self._distance(self.agent_position, obj.position)
            }
        }

    def _action_sort(self, params: Dict[str, Any]) -> Dict[str, Any]:
        target_id = params.get("target_id", "")
        zone = params.get("zone", "")
        obj = self.objects.get(target_id)
        if not obj:
            return {"success": False, "error": f"目标不存在: {target_id}"}

        if obj.state != "grasped":
            return {"success": False, "error": f"需要先抓取目标: {target_id}"}

        if "target_zone" in obj.attributes and obj.attributes["target_zone"] == zone:
            obj.attributes["sorted"] = True
            obj.state = "sorted"
            return {"success": True, "message": f"成功分类: {target_id} -> {zone}"}
        return {"success": False, "error": f"分类区域不匹配: 期望{obj.attributes.get('target_zone', '?')}, 实际{zone}"}

    def _action_assemble(self, params: Dict[str, Any]) -> Dict[str, Any]:
        part_id = params.get("part_id", "")
        obj = self.objects.get(part_id)
        if not obj:
            return {"success": False, "error": f"零件不存在: {part_id}"}

        current_order = obj.attributes.get("assembly_order", -1)
        assembled_count = sum(1 for o in self.objects.values() if o.attributes.get("assembled", False))
        if current_order != assembled_count:
            return {"success": False, "error": f"组装顺序错误: 需要先组装第{assembled_count}个零件"}

        obj.attributes["assembled"] = True
        obj.state = "assembled"
        return {"success": True, "message": f"成功组装: {part_id}"}

    def _action_process_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        dataset_id = params.get("dataset_id", "")
        obj = self.objects.get(dataset_id)
        if not obj:
            return {"success": False, "error": f"数据集不存在: {dataset_id}"}

        if obj.attributes.get("processed", False):
            return {"success": False, "error": f"数据集已处理: {dataset_id}"}

        quality = obj.attributes.get("quality", 0.5)
        new_quality = min(1.0, quality + random.uniform(0.1, 0.3))
        obj.attributes["processed"] = True
        obj.attributes["quality"] = new_quality
        obj.state = "processed"
        return {"success": True, "message": f"成功处理: {dataset_id}", "quality": new_quality}

    def _action_navigate(self, params: Dict[str, Any]) -> Dict[str, Any]:
        waypoint_id = params.get("waypoint_id", "")
        obj = self.objects.get(waypoint_id)
        if not obj:
            return {"success": False, "error": f"路径点不存在: {waypoint_id}"}

        visited_count = sum(1 for o in self.objects.values() if o.attributes.get("visited", False))
        expected_order = obj.attributes.get("order", -1)
        if expected_order != visited_count:
            return {"success": False, "error": f"路径点顺序错误: 需要先访问第{visited_count}个路径点"}

        self.agent_position = obj.position.copy()
        obj.attributes["visited"] = True
        obj.state = "visited"
        return {"success": True, "message": f"成功到达: {waypoint_id}", "position": self.agent_position}

    def _distance(self, pos1: Dict[str, float], pos2: Dict[str, float]) -> float:
        return (
            (pos1.get("x", 0) - pos2.get("x", 0)) ** 2 +
            (pos1.get("y", 0) - pos2.get("y", 0)) ** 2 +
            (pos1.get("z", 0) - pos2.get("z", 0)) ** 2
        ) ** 0.5

    def _calculate_reward(self) -> float:
        if self.task_type == TaskType.SORTING:
            sorted_count = sum(1 for o in self.objects.values() if o.attributes.get("sorted", False))
            return sorted_count / len(self.objects) if self.objects else 0.0
        elif self.task_type == TaskType.NAVIGATION:
            visited_count = sum(1 for o in self.objects.values() if o.attributes.get("visited", False))
            return visited_count / len(self.objects) if self.objects else 0.0
        elif self.task_type == TaskType.ASSEMBLY:
            assembled_count = sum(1 for o in self.objects.values() if o.attributes.get("assembled", False))
            return assembled_count / len(self.objects) if self.objects else 0.0
        elif self.task_type == TaskType.DATA_PROCESSING:
            processed = sum(1 for o in self.objects.values() if o.attributes.get("processed", False))
            quality_ok = sum(1 for o in self.objects.values() if o.attributes.get("quality", 0) >= 0.8)
            total = len(self.objects)
            if total == 0:
                return 0.0
            return (processed * 0.5 + quality_ok * 0.5) / total
        elif self.task_type == TaskType.OBJECT_MANIPULATION:
            placed_count = sum(1 for o in self.objects.values() if o.attributes.get("placed", False))
            return placed_count / len(self.objects) if self.objects else 0.0
        return 0.0

    def _check_success(self) -> bool:
        if not self.goal:
            return False
        criteria = self.goal.success_criteria
        if "all_sorted" in criteria:
            return all(o.attributes.get("sorted", False) for o in self.objects.values())
        if "all_visited" in criteria:
            return all(o.attributes.get("visited", False) for o in self.objects.values())
        if "all_assembled" in criteria:
            return all(o.attributes.get("assembled", False) for o in self.objects.values())
        if "all_processed" in criteria:
            all_processed = all(o.attributes.get("processed", False) for o in self.objects.values())
            min_quality = min((o.attributes.get("quality", 0) for o in self.objects.values()), default=1.0)
            return all_processed and min_quality >= criteria.get("min_quality", 0.8)
        if "all_placed" in criteria:
            return all(o.attributes.get("placed", False) for o in self.objects.values())
        return False

    def get_state(self) -> State:
        features = {
            "task_type": self.task_type.value,
            "step_count": self.step_count,
            "max_steps": self.max_steps,
            "done": self.done,
            "total_reward": self.total_reward,
            "agent_position": self.agent_position,
            "objects": {
                oid: {
                    "type": obj.obj_type,
                    "position": obj.position,
                    "state": obj.state,
                    "attributes": obj.attributes
                }
                for oid, obj in self.objects.items()
            }
        }
        return State(
            state_id=str(uuid4()),
            timestamp=datetime.utcnow(),
            features=features,
            raw_context=self.goal.description if self.goal else None
        )

    def reset(self) -> State:
        self.objects.clear()
        self.agent_position = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.step_count = 0
        self.done = False
        self.total_reward = 0.0
        self.action_history.clear()
        self._setup_task(self.task_type)
        return self.get_state()

    def get_available_actions(self) -> List[str]:
        base_actions = ["observe", "move", "analyze"]
        if self.task_type == TaskType.SORTING:
            return base_actions + ["grab", "place", "sort"]
        elif self.task_type == TaskType.NAVIGATION:
            return base_actions + ["navigate"]
        elif self.task_type == TaskType.ASSEMBLY:
            return base_actions + ["grab", "assemble"]
        elif self.task_type == TaskType.DATA_PROCESSING:
            return base_actions + ["process_data"]
        elif self.task_type == TaskType.OBJECT_MANIPULATION:
            return base_actions + ["grab", "place"]
        return base_actions

    def get_task_description(self) -> str:
        return self.goal.description if self.goal else "无任务描述"
