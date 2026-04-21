"""
macOS 风格 UI 组件

完全遵循 Apple Human Interface Guidelines (HIG) 设计规范
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable, List, Dict, Any
import logging

from .macos_theme import get_macos_theme_manager, MACOS_SPACING, MACOS_FONTS, MACOS_COLORS

logger = logging.getLogger(__name__)


class MacOSSidebar(ttk.Frame):
    """
    macOS 风格侧边栏
    
    HIG 规范：
    - 浮动效果，内容延伸至侧边栏下方
    - 使用 SF Pro 字体
    - 标准行高 32pt
    - 选中状态使用系统强调色
    """
    
    def __init__(self, parent, items: List[Dict[str, Any]], on_select: Optional[Callable] = None):
        super().__init__(parent)
        
        self.items = items
        self._on_select = on_select
        self._selected_index = 0
        self._item_frames = []
        
        self._create_sidebar()
    
    def _create_sidebar(self) -> None:
        """创建侧边栏"""
        # 侧边栏容器
        self.configure(padding=MACOS_SPACING["halfSpacing"])
        
        # 创建侧边栏项
        for i, item in enumerate(self.items):
            item_frame = self._create_item_frame(item, i)
            item_frame.pack(fill=tk.X, pady=2)
            self._item_frames.append(item_frame)
        
        # 默认选中第一项
        self._select_item(0)
    
    def _create_item_frame(self, item: Dict[str, Any], index: int) -> ttk.Frame:
        """创建侧边栏项"""
        frame = ttk.Frame(self)
        
        # 图标（如果有的话）
        if "icon" in item:
            icon_label = ttk.Label(frame, text=item["icon"], padding=(0, 0, MACOS_SPACING["itemSpacing"], 0))
            icon_label.pack(side=tk.LEFT)
        
        # 文本
        text_label = ttk.Label(
            frame,
            text=item.get("name", ""),
            padding=(MACOS_SPACING["itemSpacing"], 4)
        )
        text_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 绑定点击事件
        frame.bind("<Button-1>", lambda e, idx=index: self._on_item_click(idx))
        text_label.bind("<Button-1>", lambda e, idx=index: self._on_item_click(idx))
        
        return frame
    
    def _on_item_click(self, index: int) -> None:
        """侧边栏项点击事件"""
        self._select_item(index)
        if self._on_select:
            self._on_select(index, self.items[index])
    
    def _select_item(self, index: int) -> None:
        """选中侧边栏项"""
        self._selected_index = index
        
        # 更新所有项的外观
        for i, frame in enumerate(self._item_frames):
            if i == index:
                frame.configure(style="SidebarItem.Selected.TFrame")
            else:
                frame.configure(style="SidebarItem.TFrame")


class MacOSToolbar(ttk.Frame):
    """
    macOS 风格工具栏
    
    HIG 规范：
    - 位于窗口顶部
    - 包含标题和动作按钮
    - 项目分组：左侧导航、中间标题、右侧操作
    """
    
    def __init__(self, parent, title: str = "", actions: Optional[List[Dict[str, Any]]] = None):
        super().__init__(parent)
        
        self.title = title
        self.actions = actions or []
        
        self._create_toolbar()
    
    def _create_toolbar(self) -> None:
        """创建工具栏"""
        self.configure(height=MACOS_SPACING["toolbarHeight"])
        self.pack_propagate(False)
        
        # 左侧：导航控制
        leading_frame = ttk.Frame(self)
        leading_frame.pack(side=tk.LEFT, fill=tk.Y, padx=MACOS_SPACING["windowPadding"])
        
        # 中间：标题
        center_frame = ttk.Frame(self)
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(
            center_frame,
            text=self.title,
            font=(MACOS_FONTS["headline"][0], MACOS_FONTS["headline"][1], "bold"),
        )
        title_label.pack(side=tk.LEFT)
        
        # 右侧：操作按钮
        trailing_frame = ttk.Frame(self)
        trailing_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=MACOS_SPACING["windowPadding"])
        
        for action in self.actions:
            btn = ttk.Button(
                trailing_frame,
                text=action.get("text", ""),
                command=action.get("command", None),
                padding=(MACOS_SPACING["itemSpacing"], 4),
            )
            btn.pack(side=tk.LEFT, padx=2)


class MacOSSearchField(ttk.Frame):
    """
    macOS 风格搜索框
    
    HIG 规范：
    - 圆角 6pt
    - 带搜索图标
    - 半透明背景
    """
    
    def __init__(self, parent, placeholder: str = "搜索...", on_search: Optional[Callable] = None):
        super().__init__(parent)
        
        self.placeholder = placeholder
        self._on_search = on_search
        
        self._create_search_field()
    
    def _create_search_field(self) -> None:
        """创建搜索框"""
        # 搜索图标
        search_icon = ttk.Label(self, text="🔍", padding=(MACOS_SPACING["itemSpacing"], 0))
        search_icon.pack(side=tk.LEFT)
        
        # 输入框
        self.var = tk.StringVar()
        self.entry = ttk.Entry(
            self,
            textvariable=self.var,
            font=(MACOS_FONTS["body"][0], MACOS_FONTS["body"][1]),
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        
        # 绑定搜索事件
        self.entry.bind("<Return>", lambda e: self._do_search())
        self.var.trace_add("write", lambda *args: self._on_text_change())
    
    def _do_search(self) -> None:
        """执行搜索"""
        if self._on_search:
            self._on_search(self.var.get())
    
    def _on_text_change(self) -> None:
        """文本变化回调"""
        if not self.var.get():
            self.entry.delete(0, tk.END)
            self.entry.insert(0, self.placeholder)
    
    def get_value(self) -> str:
        return self.var.get()


class MacOSTable(ttk.Frame):
    """
    macOS 风格表格
    
    HIG 规范：
    - 标准行高 32pt
    - 交替行背景
    - 选中使用系统强调色
    """
    
    def __init__(self, parent, columns: List[str], data: Optional[List[tuple]] = None):
        super().__init__(parent)
        
        self.columns = columns
        self.data = data or []
        
        self._create_table()
    
    def _create_table(self) -> None:
        """创建表格"""
        # 创建 Treeview
        self.tree = ttk.Treeview(
            self,
            columns=self.columns,
            show="headings",
            selectmode="browse",
            height=10,
        )
        
        # 配置列
        for col in self.columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100, anchor=tk.W)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 加载数据
        for row in self.data:
            self.tree.insert("", tk.END, values=row)
    
    def add_row(self, values: tuple) -> None:
        """添加行"""
        self.tree.insert("", tk.END, values=values)
    
    def get_selected(self) -> Optional[str]:
        """获取选中项"""
        selection = self.tree.selection()
        if selection:
            return selection[0]
        return None
    
    def get_selected_values(self) -> Optional[tuple]:
        """获取选中项的值"""
        selection = self.tree.selection()
        if selection:
            return self.tree.item(selection[0])["values"]
        return None


class MacOSStatusBar(ttk.Frame):
    """
    macOS 风格状态栏
    
    HIG 规范：
    - 底部显示
    - 简洁信息
    - 系统颜色
    """
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._create_status_bar()
    
    def _create_status_bar(self) -> None:
        """创建状态栏"""
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(
            self,
            textvariable=self.status_var,
            font=(MACOS_FONTS["caption1"][0], MACOS_FONTS["caption1"][1]),
        )
        self.status_label.pack(side=tk.LEFT, padx=MACOS_SPACING["windowPadding"])
        
        # 右侧进度指示器
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            self,
            variable=self.progress_var,
            maximum=100,
            length=150,
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=MACOS_SPACING["windowPadding"])
    
    def set_status(self, message: str) -> None:
        """设置状态消息"""
        self.status_var.set(message)
    
    def set_progress(self, value: float) -> None:
        """设置进度"""
        self.progress_var.set(value)
