"""
任务队列UI组件

提供任务队列管理界面，支持多任务查看、优先级设置、任务排序等功能
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable
import logging

from .task_manager import TaskManager, TaskPriority, TaskStatus, TaskRecord

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class TaskQueueWidget(ttk.Frame):
    """任务队列管理组件"""
    
    def __init__(
        self,
        parent,
        task_manager: TaskManager,
        on_select_task: Optional[Callable] = None,
        on_start_task: Optional[Callable] = None,
    ):
        super().__init__(parent)
        
        self.task_manager = task_manager
        self._on_select_task = on_select_task
        self._on_start_task = on_start_task
        
        self._create_widgets()
        self._refresh_list()
    
    def _create_widgets(self) -> None:
        # 任务列表区域
        list_frame = ttk.LabelFrame(self, text="任务队列")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Treeview显示任务列表
        columns = ("ID", "标题", "状态", "优先级", "创建时间")
        self.task_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        
        # 配置列
        self.task_tree.heading("ID", text="ID")
        self.task_tree.heading("标题", text="标题")
        self.task_tree.heading("状态", text="状态")
        self.task_tree.heading("优先级", text="优先级")
        self.task_tree.heading("创建时间", text="创建时间")
        
        self.task_tree.column("ID", width=80, anchor=tk.CENTER)
        self.task_tree.column("标题", width=200, anchor=tk.W)
        self.task_tree.column("状态", width=80, anchor=tk.CENTER)
        self.task_tree.column("优先级", width=60, anchor=tk.CENTER)
        self.task_tree.column("创建时间", width=120, anchor=tk.CENTER)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.task_tree.yview)
        self.task_tree.configure(yscrollcommand=scrollbar.set)
        
        self.task_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定事件
        self.task_tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.task_tree.bind("<Double-1>", self._on_tree_double_click)
        
        # 控制按钮区域
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="添加", command=self._add_task).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="删除", command=self._remove_task).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="清空队列", command=self._clear_queue).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="刷新", command=self._refresh_list).pack(side=tk.LEFT, padx=2)
        
        # 优先级调整
        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        ttk.Button(btn_frame, text="上移", command=self._move_up).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="下移", command=self._move_down).pack(side=tk.LEFT, padx=2)
        
        # 状态显示
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(self, textvariable=self.status_var)
        status_label.pack(fill=tk.X, padx=5, pady=2)
    
    def _refresh_list(self) -> None:
        """刷新任务列表"""
        # 清空现有内容
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        
        # 添加队列任务
        for task in self.task_manager.get_queue_tasks():
            self._add_tree_item(task)
        
        # 更新状态
        status = self.task_manager.get_queue_status()
        self.status_var.set(
            f"队列中: {status['queued']} | 当前: {status['current'] or '无'} | 历史: {status['history']}"
        )
    
    def _add_tree_item(self, task: TaskRecord) -> None:
        """添加任务到Treeview"""
        priority_map = {
            TaskPriority.LOW: "低",
            TaskPriority.NORMAL: "普通",
            TaskPriority.HIGH: "高",
            TaskPriority.URGENT: "紧急",
        }
        
        status_map = {
            TaskStatus.QUEUED: "等待中",
            TaskStatus.READY: "就绪",
            TaskStatus.RUNNING: "执行中",
            TaskStatus.PAUSED: "已暂停",
            TaskStatus.COMPLETED: "已完成",
            TaskStatus.FAILED: "失败",
            TaskStatus.STOPPED: "已停止",
        }
        
        self.task_tree.insert(
            "",
            tk.END,
            values=(
                task.task_id,
                task.title[:30] + ("..." if len(task.title) > 30 else ""),
                status_map.get(task.status, task.status.value),
                priority_map.get(task.priority, "普通"),
                task.created_at.strftime("%H:%M:%S"),
            ),
            tags=(task.task_id,),
        )
    
    def _get_selected_task_id(self) -> Optional[str]:
        """获取选中的任务ID"""
        selection = self.task_tree.selection()
        if not selection:
            return None
        
        item = self.task_tree.item(selection[0])
        return item["values"][0]
    
    def _on_tree_select(self, event) -> None:
        """Treeview选择事件"""
        task_id = self._get_selected_task_id()
        if task_id and self._on_select_task:
            self._on_select_task(task_id)
    
    def _on_tree_double_click(self, event) -> None:
        """Treeview双击事件"""
        task_id = self._get_selected_task_id()
        if task_id and self._on_start_task:
            self._on_start_task(task_id)
    
    def _add_task(self) -> None:
        """添加任务"""
        # 弹出输入对话框
        dialog = tk.Toplevel(self)
        dialog.title("添加任务")
        dialog.geometry("400x200")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        
        # 任务标题
        ttk.Label(dialog, text="任务标题:").pack(fill=tk.X, padx=10, pady=5)
        title_var = tk.StringVar()
        title_entry = ttk.Entry(dialog, textvariable=title_var)
        title_entry.pack(fill=tk.X, padx=10, pady=5)
        title_entry.focus()
        
        # 优先级选择
        ttk.Label(dialog, text="优先级:").pack(fill=tk.X, padx=10, pady=5)
        priority_var = tk.StringVar(value="普通")
        priority_combo = ttk.Combobox(
            dialog,
            textvariable=priority_var,
            values=["低", "普通", "高", "紧急"],
            state="readonly",
        )
        priority_combo.pack(fill=tk.X, padx=10, pady=5)
        
        # 按钮
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def on_confirm():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("警告", "请输入任务标题")
                return
            
            priority_map = {
                "低": TaskPriority.LOW,
                "普通": TaskPriority.NORMAL,
                "高": TaskPriority.HIGH,
                "紧急": TaskPriority.URGENT,
            }
            
            self.task_manager.submit_task(
                title=title,
                priority=priority_map.get(priority_var.get(), TaskPriority.NORMAL)
            )
            
            self._refresh_list()
            dialog.destroy()
        
        ttk.Button(btn_frame, text="确定", command=on_confirm).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
    
    def _remove_task(self) -> None:
        """删除选中的任务"""
        task_id = self._get_selected_task_id()
        if not task_id:
            messagebox.showwarning("警告", "请先选择要删除的任务")
            return
        
        if messagebox.askyesno("确认", f"确定要删除任务 {task_id} 吗？"):
            if self.task_manager.remove_task(task_id):
                self._refresh_list()
    
    def _clear_queue(self) -> None:
        """清空队列"""
        if messagebox.askyesno("确认", "确定要清空所有队列任务吗？"):
            self.task_manager.clear_queue()
            self._refresh_list()
    
    def _move_up(self) -> None:
        """上移选中的任务"""
        task_id = self._get_selected_task_id()
        if not task_id:
            return
        
        queue = self.task_manager._queue
        if task_id in queue:
            idx = queue.index(task_id)
            if idx > 0:
                queue[idx], queue[idx - 1] = queue[idx - 1], queue[idx]
                self._refresh_list()
    
    def _move_down(self) -> None:
        """下移选中的任务"""
        task_id = self._get_selected_task_id()
        if not task_id:
            return
        
        queue = self.task_manager._queue
        if task_id in queue:
            idx = queue.index(task_id)
            if idx < len(queue) - 1:
                queue[idx], queue[idx + 1] = queue[idx + 1], queue[idx]
                self._refresh_list()


class TaskHistoryWidget(ttk.Frame):
    """任务历史查看组件"""
    
    def __init__(self, parent, task_manager: TaskManager):
        super().__init__(parent)
        
        self.task_manager = task_manager
        
        self._create_widgets()
        self._refresh_list()
    
    def _create_widgets(self) -> None:
        # 历史任务列表
        list_frame = ttk.LabelFrame(self, text="历史任务")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ("ID", "标题", "状态", "完成时间")
        self.history_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        
        self.history_tree.heading("ID", text="ID")
        self.history_tree.heading("标题", text="标题")
        self.history_tree.heading("状态", text="状态")
        self.history_tree.heading("完成时间", text="完成时间")
        
        self.history_tree.column("ID", width=80, anchor=tk.CENTER)
        self.history_tree.column("标题", width=250, anchor=tk.W)
        self.history_tree.column("状态", width=80, anchor=tk.CENTER)
        self.history_tree.column("完成时间", width=120, anchor=tk.CENTER)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 双击查看详情
        self.history_tree.bind("<Double-1>", self._on_double_click)
        
        # 按钮
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="刷新", command=self._refresh_list).pack(side=tk.RIGHT, padx=2)
        ttk.Button(btn_frame, text="清空历史", command=self._clear_history).pack(side=tk.RIGHT, padx=2)
    
    def _refresh_list(self) -> None:
        """刷新历史列表"""
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        status_map = {
            TaskStatus.COMPLETED: "已完成",
            TaskStatus.FAILED: "失败",
            TaskStatus.STOPPED: "已停止",
        }
        
        for task in self.task_manager.get_history_tasks():
            completed_time = task.completed_at.strftime("%Y-%m-%d %H:%M") if task.completed_at else ""
            
            self.history_tree.insert(
                "",
                tk.END,
                values=(
                    task.task_id,
                    task.title[:40] + ("..." if len(task.title) > 40 else ""),
                    status_map.get(task.status, task.status.value),
                    completed_time,
                ),
            )
    
    def _on_double_click(self, event) -> None:
        """双击查看详情"""
        selection = self.history_tree.selection()
        if not selection:
            return
        
        item = self.history_tree.item(selection[0])
        task_id = item["values"][0]
        
        task = self.task_manager.get_task(task_id)
        if task:
            self._show_task_details(task)
    
    def _show_task_details(self, task: TaskRecord) -> None:
        """显示任务详情"""
        dialog = tk.Toplevel(self)
        dialog.title(f"任务详情 - {task.task_id}")
        dialog.geometry("500x400")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        
        # 详情文本
        text = scrolledtext.ScrolledText(dialog, wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        details = f"""任务ID: {task.task_id}
标题: {task.title}
状态: {task.status.value}
优先级: {task.priority.name}
创建时间: {task.created_at.strftime('%Y-%m-%d %H:%M:%S')}
开始时间: {task.started_at.strftime('%Y-%m-%d %H:%M:%S') if task.started_at else '未开始'}
完成时间: {task.completed_at.strftime('%Y-%m-%d %H:%M:%S') if task.completed_at else '未完成'}
错误信息: {task.error_message or '无'}

元数据:
{task.metadata}
"""
        
        text.insert(tk.END, details)
        text.config(state=tk.DISABLED)
    
    def _clear_history(self) -> None:
        """清空历史"""
        if messagebox.askyesno("确认", "确定要清空所有历史记录吗？"):
            self.task_manager.clear_history()
            self._refresh_list()
