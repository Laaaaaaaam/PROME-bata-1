"""
网页学习任务适配器
将网页学习任务转换为PROME原生架构可理解的目标
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from uuid import uuid4


@dataclass
class WebLearningGoal:
    """网页学习目标"""
    game_name: str
    tutorial_keywords: List[str] = field(default_factory=lambda: ["教程", "攻略", "指南", "教学"])
    max_pages: int = 5
    target_skills: int = 3
    search_engine: str = "baidu"


class WebLearningTaskAdapter:
    """
    网页学习任务适配器
    
    将网页学习任务转换为PROME原生架构可理解的目标，
    通过三层循环驱动整个流程。
    
    六大模块协作：
    1. 感知管道 - 截屏、OCR识别网页内容
    2. 三脑架构 - Archivist记录状态、Planner规划动作、Actor执行操作
    3. 世界状态图 - 存储网页状态、记录页面关系
    4. 记忆系统 - 存储教程内容、检索相似案例
    5. 三层循环 - Inner执行任务、Middle分析失败、Outer学习技能
    6. 四级蒸馏 - L0日志→L1房间知识→L2会话知识→L3跨游戏原则
    """
    
    def __init__(self, goal: WebLearningGoal):
        self.goal = goal
        self.task_id = uuid4().hex[:12]
        
    def to_goal_string(self) -> str:
        """
        转换为Inner Loop可理解的目标字符串
        
        Returns:
            目标描述字符串
        """
        return (
            f"在浏览器中搜索并学习 {self.goal.game_name} 的游戏教程，"
            f"找到至少 {self.goal.target_skills} 个可学习的技能，"
            f"最多浏览 {self.goal.max_pages} 个页面。"
            f"搜索关键词建议: {self.goal.game_name} {' '.join(self.goal.tutorial_keywords)}"
        )
    
    def get_initial_context(self) -> Dict[str, Any]:
        """
        获取初始上下文
        
        Returns:
            上下文字典
        """
        return {
            "task_type": "web_learning",
            "task_id": self.task_id,
            "game_name": self.goal.game_name,
            "requires_browser": True,
            "search_engine": self.goal.search_engine,
            "tutorial_keywords": self.goal.tutorial_keywords,
            "max_pages": self.goal.max_pages,
            "target_skills": self.goal.target_skills,
            "expected_elements": [
                "搜索框", "搜索按钮", "链接", "文字内容",
                "教程", "攻略", "指南", "教学"
            ],
            "success_criteria": [
                f"找到 {self.goal.target_skills} 个以上可学习的游戏技能",
                f"浏览不超过 {self.goal.max_pages} 个页面",
                "教程内容已存储到记忆系统"
            ]
        }
    
    def get_search_url(self) -> str:
        """获取搜索引擎URL"""
        urls = {
            "baidu": "https://www.baidu.com",
            "google": "https://www.google.com",
            "bing": "https://www.bing.com"
        }
        return urls.get(self.goal.search_engine, urls["baidu"])
    
    def get_search_query(self) -> str:
        """获取搜索查询词"""
        return f"{self.goal.game_name} {' '.join(self.goal.tutorial_keywords)}"
    
    def check_completion(self, state: Any, execution_logs: List[Any]) -> Dict[str, Any]:
        """
        检查任务是否完成
        
        Args:
            state: 当前状态
            execution_logs: 执行日志列表
            
        Returns:
            完成状态
        """
        pages_visited = len([log for log in execution_logs if log.get("action", {}).get("skill_name") == "navigate_url"])
        skills_learned = len([log for log in execution_logs if log.get("action", {}).get("skill_name") == "learn_tutorial"])
        
        completed = (
            skills_learned >= self.goal.target_skills or
            pages_visited >= self.goal.max_pages
        )
        
        return {
            "completed": completed,
            "pages_visited": pages_visited,
            "skills_learned": skills_learned,
            "target_skills": self.goal.target_skills,
            "max_pages": self.goal.max_pages,
            "success": skills_learned >= self.goal.target_skills
        }


def create_web_learning_task(
    game_name: str,
    tutorial_keywords: Optional[List[str]] = None,
    max_pages: int = 5,
    target_skills: int = 3
) -> WebLearningTaskAdapter:
    """
    创建网页学习任务
    
    Args:
        game_name: 游戏名称
        tutorial_keywords: 教程关键词
        max_pages: 最大页面数
        target_skills: 目标技能数
        
    Returns:
        任务适配器
    """
    goal = WebLearningGoal(
        game_name=game_name,
        tutorial_keywords=tutorial_keywords or ["教程", "攻略", "指南"],
        max_pages=max_pages,
        target_skills=target_skills
    )
    
    return WebLearningTaskAdapter(goal)
