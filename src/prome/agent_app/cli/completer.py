"""
自动补全器

提供命令和参数的自动补全功能
"""

from typing import List, Optional
import logging

from .commands import CommandRegistry

logger = logging.getLogger(__name__)


class AutoCompleter:
    """自动补全器"""
    
    def __init__(
        self,
        command_registry: CommandRegistry,
        template_manager=None,
    ):
        self.command_registry = command_registry
        self.template_manager = template_manager
        
        self._completions: List[str] = []
        self._completion_index = 0
    
    def complete(self, text: str, state: int) -> Optional[str]:
        if state == 0:
            self._completions = self._get_completions(text)
            self._completion_index = 0
        
        if self._completion_index < len(self._completions):
            completion = self._completions[self._completion_index]
            self._completion_index += 1
            return completion
        
        return None
    
    def _get_completions(self, text: str) -> List[str]:
        if not text:
            return self.command_registry.list_commands()
        
        parts = text.split()
        
        if len(parts) == 1 and not text.endswith(' '):
            return self._complete_command(parts[0])
        
        command = parts[0].lower()
        
        if self.command_registry.has(command):
            return self._complete_arguments(command, parts[1:], text)
        
        return []
    
    def _complete_command(self, prefix: str) -> List[str]:
        commands = self.command_registry.list_commands()
        
        return [cmd for cmd in commands if cmd.startswith(prefix.lower())]
    
    def _complete_arguments(
        self,
        command: str,
        args: List[str],
        full_text: str,
    ) -> List[str]:
        completions = []
        
        if command in ["task", "run"]:
            pass
        
        elif command == "templates":
            if self.template_manager:
                categories = self.template_manager.get_categories()
                current_arg = args[-1] if args else ""
                completions = [cat for cat in categories if cat.startswith(current_arg)]
        
        elif command == "history":
            if not args:
                completions = ["5", "10", "20", "50"]
        
        elif command == "config":
            if not args:
                completions = ["save"]
        
        elif command in ["help", "exit", "quit", "clear", "status"]:
            pass
        
        if completions:
            base = " ".join(full_text.split()[:-1]) + " "
            return [base + c for c in completions]
        
        return []
    
    def add_dynamic_completions(self, items: List[str]) -> None:
        pass
