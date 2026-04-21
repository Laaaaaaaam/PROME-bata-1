#!/usr/bin/env python3
"""Main agent system startup script"""

from prome.memory.manager import MemoryManagerImpl
from prome.skills.registry import SkillRegistryImpl
from prome.sandbox.simulator import SimulationSandboxImpl
from prome.llm.provider import LLMProvider
from prome.loops.inner import InnerLoop
from prome.loops.middle import MiddleLoop
from prome.loops.outer import EnhancedOuterLoop as OuterLoop
from prome.core.schemas import State
from datetime import datetime


def main():
    """Main function to run the agent system"""
    print("Starting Prome Agent System...")
    
    # Initialize components
    memory_manager = MemoryManagerImpl()
    skill_registry = SkillRegistryImpl()
    sandbox = SimulationSandboxImpl()
    llm_provider = LLMProvider()
    
    # Initialize loops
    inner_loop = InnerLoop(memory_manager, skill_registry, llm_provider)
    middle_loop = MiddleLoop(memory_manager, llm_provider)
    outer_loop = OuterLoop(memory_manager, skill_registry, sandbox, llm_provider)
    
    # Register some basic skills
    def default_skill():
        return "Default skill executed"
    
    def test_skill(message):
        return f"Test skill received: {message}"
    
    skill_registry.register_skill("default", default_skill)
    skill_registry.register_skill("test", test_skill)
    
    # Initial state
    initial_state = State(
        features={"status": "initial", "counter": 0}
    )
    
    # Goal
    goal = "Increase counter to 5"
    
    print(f"Initial state: {initial_state.features}")
    print(f"Goal: {goal}")
    
    # Run the system
    current_state = initial_state
    for i in range(10):  # Max 10 iterations
        print(f"\nIteration {i+1}:")
        
        # Inner loop: select and execute action
        execution_log = inner_loop.run(current_state, goal)
        action = execution_log.action
        print(f"Executed action: {action.skill_name} with parameters {action.parameters}")
        
        # Middle loop: analyze failure if needed
        result = skill_registry.execute_skill(action)
        if not result.get("success", True):
            print(f"Action failed: {result.get('error', 'Unknown error')}")
            hypotheses = middle_loop.run(current_state, action, result)
            print(f"Generated hypotheses: {len(hypotheses)}")
            
            # Outer loop: validate hypotheses and distill skills
            success = outer_loop.run(hypotheses)
            if success:
                print("Successfully distilled new skill")
        else:
            print(f"Action succeeded: {result.get('result', 'Success')}")
        
        # Update state
        current_state = State(
            features={**current_state.features, "counter": current_state.features.get("counter", 0) + 1}
        )
        print(f"Updated state: {current_state.features}")
        
        # Check if goal achieved
        if current_state.features.get("counter", 0) >= 5:
            print("Goal achieved!")
            break
    
    print("\nAgent system finished")


if __name__ == "__main__":
    main()