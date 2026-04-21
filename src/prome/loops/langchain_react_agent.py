"""
基于LangChain的ReAct智能体架构
实现完整的Inner Loop流程：感知 -> 推理 -> 决策 -> 执行
"""
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from uuid import uuid4

from langchain.schema import AgentAction, AgentFinish
from langchain.agents import AgentExecutor
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatZhipuAI
from langchain_core.prompts import PromptTemplate

from ..foundation.schemas import State, Action, ExecutionLog
from ..core.config import settings
from ..memory.json_vector_db import JSONVectorDB
from ..skills.primitives.mock_actions import get_all_skills, get_skill_schemas

logger = logging.getLogger(__name__)


class ReactAgent:
    """
    基于LangChain的ReAct智能体
    实现完整的Inner Loop流程
    """
    
    def __init__(self, vector_db_path: str = "data/vector_db.json"):
        """
        初始化ReAct智能体
        
        Args:
            vector_db_path: JSON向量数据库路径
        """
        self.vector_db = JSONVectorDB(vector_db_path)
        self.skills = get_all_skills()
        self.skill_schemas = get_skill_schemas()
        self.execution_history: List[ExecutionLog] = []
        
        self.llm = self._init_llm()
        self.tools = self._create_tools()
        self.agent_executor = self._create_agent_executor()
        
        logger.info("ReAct智能体初始化完成")
    
    def _init_llm(self):
        """初始化LLM"""
        try:
            if "gpt" in settings.llm_model.lower():
                return ChatOpenAI(
                    model=settings.llm_model,
                    temperature=0.7,
                    api_key=settings.llm_api_key
                )
            elif "glm" in settings.llm_model.lower():
                return ChatZhipuAI(
                    model=settings.llm_model,
                    temperature=0.7,
                    api_key=settings.llm_api_key
                )
            else:
                logger.warning(f"不支持的模型: {settings.llm_model}，使用默认配置")
                return ChatOpenAI(
                    model="gpt-3.5-turbo",
                    temperature=0.7,
                    api_key=settings.llm_api_key
                )
        except Exception as e:
            logger.error(f"初始化LLM失败: {e}")
            raise
    
    def _create_tools(self) -> List[Tool]:
        """创建LangChain工具"""
        tools = []
        
        for skill_name, skill_func in self.skills.items():
            schema = self.skill_schemas.get(skill_name, {})
            
            def make_tool_func(func):
                def tool_func(**kwargs):
                    return func(**kwargs)
                return tool_func
            
            tool = Tool(
                name=skill_name,
                description=schema.get("description", f"执行{skill_name}操作"),
                func=make_tool_func(skill_func)
            )
            tools.append(tool)
        
        logger.info(f"创建了 {len(tools)} 个工具")
        return tools
    
    def _create_agent_executor(self) -> AgentExecutor:
        """创建Agent执行器"""
        from langchain.agents import create_react_agent
        
        prompt = self._create_react_prompt()
        
        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True
        )
        
        return agent_executor
    
    def _create_react_prompt(self) -> PromptTemplate:
        """创建ReAct提示模板"""
        template = """你是一个智能体，需要通过思考和行动来完成任务。

你可以使用以下工具：
{tools}

使用以下格式：

Question: 你需要回答的问题
Thought: 你应该思考要做什么
Action: 要采取的行动，应该是 [{tool_names}] 中的一个
Action Input: 行动的输入参数（JSON格式）
Observation: 行动的结果
... (这个 Thought/Action/Action Input/Observation 可以重复N次)
Thought: 我现在知道最终答案了
Final Answer: 最终答案

开始！

Question: {input}
Thought: {agent_scratchpad}"""
        
        return PromptTemplate.from_template(template)
    
    def perceive(self, current_state: State) -> Dict[str, Any]:
        """
        感知环节：从当前状态和向量数据库中获取上下文信息
        
        Args:
            current_state: 当前环境状态
            
        Returns:
            感知到的上下文信息
        """
        logger.info("=== 感知环节 ===")
        
        context = {
            "current_state": current_state.features,
            "timestamp": current_state.timestamp.isoformat()
        }
        
        if current_state.raw_context:
            similar_items = self.vector_db.retrieve_similar(
                current_state.raw_context,
                top_k=3
            )
            context["similar_experiences"] = similar_items
            logger.info(f"检索到 {len(similar_items)} 条相似经验")
        
        recent_logs = self.execution_history[-5:] if self.execution_history else []
        context["recent_actions"] = [
            {
                "action": log.action.skill_name,
                "success": log.success,
                "timestamp": log.timestamp.isoformat()
            }
            for log in recent_logs
        ]
        
        logger.info(f"感知完成，上下文包含 {len(context)} 个维度")
        return context
    
    def reason(self, goal: str, context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        """
        推理环节：基于目标进行推理，生成行动计划
        
        Args:
            goal: 目标任务
            context: 感知到的上下文
            
        Returns:
            (思考过程, 行动计划)
        """
        logger.info("=== 推理环节 ===")
        logger.info(f"目标: {goal}")
        
        reasoning_context = {
            "goal": goal,
            "context": context,
            "available_skills": list(self.skills.keys())
        }
        
        logger.info(f"可用技能: {list(self.skills.keys())}")
        
        return "基于当前状态和目标进行推理", reasoning_context
    
    def decide(self, reasoning_result: Tuple[str, Dict[str, Any]]) -> AgentAction:
        """
        决策环节：根据推理结果选择具体的行动
        
        Args:
            reasoning_result: 推理结果
            
        Returns:
            要执行的行动
        """
        logger.info("=== 决策环节 ===")
        
        thought, context = reasoning_result
        goal = context["goal"]
        
        try:
            result = self.agent_executor.invoke({"input": goal})
            
            if isinstance(result, dict):
                if "output" in result:
                    logger.info(f"决策完成，生成最终答案")
                    return AgentFinish(
                        return_values={"output": result["output"]},
                        log=str(result)
                    )
                else:
                    logger.warning(f"未知的决策结果格式: {result}")
                    return AgentFinish(
                        return_values={"output": str(result)},
                        log=str(result)
                    )
        except Exception as e:
            logger.error(f"决策过程出错: {e}")
            return AgentFinish(
                return_values={"output": f"决策失败: {str(e)}"},
                log=f"Error: {str(e)}"
            )
    
    def execute(self, action: AgentAction, current_state: State) -> Dict[str, Any]:
        """
        执行环节：执行决策的行动并记录结果
        
        Args:
            action: 要执行的行动
            current_state: 当前状态
            
        Returns:
            执行结果
        """
        logger.info("=== 执行环节 ===")
        
        if isinstance(action, AgentFinish):
            logger.info("任务完成，无需执行更多行动")
            return {
                "success": True,
                "message": "任务完成",
                "output": action.return_values.get("output", "")
            }
        
        skill_name = action.tool
        parameters = action.tool_input if isinstance(action.tool_input, dict) else {}
        
        logger.info(f"执行技能: {skill_name}, 参数: {parameters}")
        
        try:
            skill_func = self.skills.get(skill_name)
            if not skill_func:
                raise ValueError(f"未找到技能: {skill_name}")
            
            result = skill_func(**parameters)
            
            execution_log = ExecutionLog(
                pre_state=current_state,
                action=Action(skill_name=skill_name, parameters=parameters),
                expected_outcome=f"执行{skill_name}",
                actual_feedback=result,
                post_state=self._create_post_state(current_state, result),
                success=result.get("success", False),
                error_delta=None if result.get("success") else result.get("message", "")
            )
            
            self.execution_history.append(execution_log)
            
            self.vector_db.store(
                item_id=str(execution_log.log_id),
                content=f"{skill_name}: {parameters}",
                metadata={
                    "skill_name": skill_name,
                    "success": result.get("success", False),
                    "timestamp": execution_log.timestamp.isoformat()
                }
            )
            
            logger.info(f"执行完成，结果: {result.get('message', '成功')}")
            return result
            
        except Exception as e:
            logger.error(f"执行失败: {e}")
            error_result = {
                "success": False,
                "error": str(e),
                "message": f"执行失败: {str(e)}"
            }
            
            execution_log = ExecutionLog(
                pre_state=current_state,
                action=Action(skill_name=skill_name, parameters=parameters),
                expected_outcome=f"执行{skill_name}",
                actual_feedback=error_result,
                post_state=current_state,
                success=False,
                error_delta=str(e)
            )
            
            self.execution_history.append(execution_log)
            return error_result
    
    def _create_post_state(self, pre_state: State, result: Dict[str, Any]) -> State:
        """创建执行后的状态"""
        new_features = pre_state.features.copy()
        new_features["last_action_result"] = result
        new_features["last_updated"] = datetime.utcnow().isoformat()
        
        return State(
            state_id=str(uuid4()),
            timestamp=datetime.utcnow(),
            features=new_features,
            raw_context=pre_state.raw_context
        )
    
    def run_inner_loop(self, initial_state: State, goal: str, max_iterations: int = 5) -> Dict[str, Any]:
        """
        运行完整的Inner Loop循环
        
        Args:
            initial_state: 初始状态
            goal: 目标任务
            max_iterations: 最大迭代次数
            
        Returns:
            执行结果
        """
        logger.info("=" * 50)
        logger.info("开始Inner Loop循环")
        logger.info(f"目标: {goal}")
        logger.info(f"最大迭代次数: {max_iterations}")
        logger.info("=" * 50)
        
        current_state = initial_state
        iteration = 0
        all_results = []
        
        while iteration < max_iterations:
            iteration += 1
            logger.info(f"\n--- 迭代 {iteration}/{max_iterations} ---")
            
            context = self.perceive(current_state)
            
            reasoning_result = self.reason(goal, context)
            
            action = self.decide(reasoning_result)
            
            if isinstance(action, AgentFinish):
                logger.info("智能体决定完成任务")
                result = {
                    "success": True,
                    "message": "任务完成",
                    "output": action.return_values.get("output", ""),
                    "iterations": iteration,
                    "execution_history": [
                        {
                            "action": log.action.skill_name,
                            "success": log.success,
                            "timestamp": log.timestamp.isoformat()
                        }
                        for log in self.execution_history
                    ]
                }
                logger.info("=" * 50)
                logger.info("Inner Loop循环完成")
                logger.info("=" * 50)
                return result
            
            execution_result = self.execute(action, current_state)
            all_results.append(execution_result)
            
            if execution_result.get("success"):
                current_state = self._create_post_state(current_state, execution_result)
            else:
                logger.warning(f"执行失败: {execution_result.get('error', '未知错误')}")
        
        logger.warning("达到最大迭代次数，任务未完成")
        logger.info("=" * 50)
        logger.info("Inner Loop循环结束（达到最大迭代次数）")
        logger.info("=" * 50)
        
        return {
            "success": False,
            "message": "达到最大迭代次数",
            "iterations": iteration,
            "execution_history": [
                {
                    "action": log.action.skill_name,
                    "success": log.success,
                    "timestamp": log.timestamp.isoformat()
                }
                for log in self.execution_history
            ]
        }
    
    def get_execution_history(self) -> List[ExecutionLog]:
        """获取执行历史"""
        return self.execution_history
    
    def clear_history(self):
        """清空执行历史"""
        self.execution_history.clear()
        logger.info("执行历史已清空")
