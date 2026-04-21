"""
命令注册器

管理CLI命令
"""

from typing import Any, Callable, Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class CommandRegistry:
    """命令注册器"""
    
    def __init__(self):
        self._commands: Dict[str, Tuple[str, Callable]] = {}
        self._aliases: Dict[str, str] = {}
    
    def register(
        self,
        name: str,
        handler: Callable,
        description: str = "",
        aliases: Optional[List[str]] = None,
    ) -> None:
        self._commands[name] = (description, handler)
        
        if aliases:
            for alias in aliases:
                self._aliases[alias] = name
        
        logger.debug(f"注册命令: {name}")
    
    def unregister(self, name: str) -> bool:
        if name in self._commands:
            del self._commands[name]
            
            for alias, cmd in list(self._aliases.items()):
                if cmd == name:
                    del self._aliases[alias]
            
            return True
        return False
    
    def has(self, name: str) -> bool:
        return name in self._commands or name in self._aliases
    
    def get(self, name: str) -> Optional[Tuple[str, Callable]]:
        if name in self._commands:
            return self._commands[name]
        
        if name in self._aliases:
            real_name = self._aliases[name]
            return self._commands.get(real_name)
        
        return None
    
    def execute(self, name: str, args: List[str]) -> Any:
        cmd = self.get(name)
        
        if cmd is None:
            raise ValueError(f"未知命令: {name}")
        
        _, handler = cmd
        return handler(args)
    
    def list_commands(self) -> List[str]:
        return list(self._commands.keys())
    
    def get_description(self, name: str) -> str:
        cmd = self.get(name)
        return cmd[0] if cmd else ""
    
    def get_all_descriptions(self) -> Dict[str, str]:
        return {name: desc for name, (desc, _) in self._commands.items()}
