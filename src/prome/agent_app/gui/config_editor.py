"""
可视化配置编辑器组件

提供表单化配置编辑、实时验证、配置方案管理等功能
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class ConfigEditorWidget(ttk.Frame):
    """
    可视化配置编辑器
    
    功能：
    - 表单化配置编辑（自动生成）
    - 实时配置验证
    - 配置方案管理（多套配置保存/切换）
    - 配置导入/导出（JSON/YAML）
    """
    
    def __init__(
        self,
        parent,
        config: Any,
        on_save: Optional[Callable] = None,
    ):
        super().__init__(parent)
        
        self.config = config
        self._on_save = on_save
        self._widgets: Dict[str, tk.Widget] = {}
        self._variables: Dict[str, Any] = {}
        self._original_values: Dict[str, Any] = {}
        self._config_profiles: Dict[str, Dict] = {}
        
        self._create_widgets()
        self._load_config_values()
    
    def _create_widgets(self) -> None:
        # 使用Notebook分组显示配置
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 根据配置对象动态创建页面
        self._build_config_pages(notebook)
        
        # 操作按钮区域
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(btn_frame, text="保存", command=self._save_config).pack(side=tk.RIGHT, padx=2)
        ttk.Button(btn_frame, text="重置", command=self._reset_config).pack(side=tk.RIGHT, padx=2)
        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.RIGHT, fill=tk.Y, padx=10)
        ttk.Button(btn_frame, text="导出", command=self._export_config).pack(side=tk.RIGHT, padx=2)
        ttk.Button(btn_frame, text="导入", command=self._import_config).pack(side=tk.RIGHT, padx=2)
        ttk.Separator(btn_frame, orient=tk.VERTICAL).pack(side=tk.RIGHT, fill=tk.Y, padx=10)
        ttk.Button(btn_frame, text="保存方案", command=self._save_profile).pack(side=tk.RIGHT, padx=2)
        
        # 状态显示
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(self, textvariable=self.status_var)
        status_label.pack(fill=tk.X, padx=5, pady=2)
    
    def _build_config_pages(self, notebook: ttk.Notebook) -> None:
        """构建配置页面"""
        # 获取配置字典
        if hasattr(self.config, 'to_dict'):
            config_dict = self.config.to_dict()
        elif isinstance(self.config, dict):
            config_dict = self.config
        else:
            config_dict = {}
        
        # 分组
        groups = {
            "通用设置": {},
            "错误处理": {},
            "界面设置": {},
            "其他": {}
        }
        
        for key, value in config_dict.items():
            if 'error' in key.lower() or 'handling' in key.lower():
                groups["错误处理"][key] = value
            elif 'ui' in key.lower() or 'window' in key.lower() or 'theme' in key.lower():
                groups["界面设置"][key] = value
            elif key in ['name', 'version', 'description']:
                groups["通用设置"][key] = value
            else:
                groups["其他"][key] = value
        
        # 创建页面
        for group_name, items in groups.items():
            if items:
                frame = ttk.Frame(notebook)
                self._build_config_form(frame, items, group_name)
                notebook.add(frame, text=group_name)
    
    def _build_config_form(self, parent: ttk.Frame, config_dict: Dict, group_name: str) -> None:
        """构建配置表单"""
        row = 0
        
        for field_name, field_value in config_dict.items():
            ttk.Label(parent, text=field_name).grid(
                row=row, column=0, sticky=tk.W, padx=5, pady=3
            )
            
            widget = self._create_widget_for_value(parent, field_name, field_value)
            widget.grid(row=row, column=1, sticky=tk.EW, padx=5, pady=3)
            
            # 添加类型提示
            type_hint = ttk.Label(
                parent,
                text=f"({type(field_value).__name__})",
                foreground="gray",
                font=("Microsoft YaHei", 8)
            )
            type_hint.grid(row=row, column=2, sticky=tk.W, padx=5)
            
            self._widgets[field_name] = widget
            row += 1
        
        # 配置列权重
        parent.columnconfigure(1, weight=1)
    
    def _create_widget_for_value(self, parent, field_name: str, value: Any) -> tk.Widget:
        """根据值类型创建对应控件"""
        if isinstance(value, bool):
            var = tk.BooleanVar(value=value)
            widget = ttk.Checkbutton(parent, variable=var)
            self._variables[field_name] = var
        
        elif isinstance(value, int):
            var = tk.IntVar(value=value)
            widget = ttk.Spinbox(
                parent,
                from_=0,
                to=999999,
                textvariable=var
            )
            self._variables[field_name] = var
        
        elif isinstance(value, float):
            var = tk.DoubleVar(value=value)
            widget = ttk.Spinbox(
                parent,
                from_=0.0,
                to=999.99,
                increment=0.1,
                textvariable=var
            )
            self._variables[field_name] = var
        
        elif isinstance(value, (dict, list)):
            var = tk.StringVar(value=json.dumps(value, ensure_ascii=False))
            widget = ttk.Entry(parent, textvariable=var)
            self._variables[field_name] = var
        
        else:  # string or other types
            var = tk.StringVar(value=str(value))
            widget = ttk.Entry(parent, textvariable=var)
            self._variables[field_name] = var
        
        return widget
    
    def _load_config_values(self) -> None:
        """加载配置值"""
        if hasattr(self.config, 'to_dict'):
            config_dict = self.config.to_dict()
        elif isinstance(self.config, dict):
            config_dict = self.config
        else:
            return
        
        # 保存原始值
        self._original_values = config_dict.copy()
    
    def _get_current_values(self) -> Dict[str, Any]:
        """获取当前表单值"""
        values = {}
        
        for field_name, var in self._variables.items():
            try:
                values[field_name] = var.get()
            except Exception as e:
                logger.warning(f"获取字段{field_name}值失败: {e}")
                values[field_name] = None
        
        return values
    
    def _validate_config(self) -> List[str]:
        """验证配置"""
        errors = []
        
        for field_name, var in self._variables.items():
            try:
                value = var.get()
                
                # 基本验证
                if value is None:
                    errors.append(f"{field_name}: 值不能为空")
                
            except tk.TclError as e:
                errors.append(f"{field_name}: {str(e)}")
        
        return errors
    
    def _save_config(self) -> None:
        """保存配置"""
        # 验证
        errors = self._validate_config()
        if errors:
            messagebox.showerror(
                "验证错误",
                "配置验证失败:\n" + "\n".join(errors)
            )
            return
        
        # 获取当前值
        values = self._get_current_values()
        
        # 调用保存回调
        if self._on_save:
            try:
                self._on_save(values)
                self.status_var.set(f"配置已保存 - {datetime.now().strftime('%H:%M:%S')}")
            except Exception as e:
                messagebox.showerror("保存失败", f"保存配置时发生错误:\n{str(e)}")
                self.status_var.set("保存失败")
        else:
            self.status_var.set("配置已更新（未设置保存回调）")
    
    def _reset_config(self) -> None:
        """重置配置"""
        if messagebox.askyesno("确认", "确定要重置所有配置吗？"):
            for field_name, original_value in self._original_values.items():
                if field_name in self._variables:
                    var = self._variables[field_name]
                    try:
                        var.set(original_value)
                    except Exception as e:
                        logger.warning(f"重置字段{field_name}失败: {e}")
            
            self.status_var.set("配置已重置")
    
    def _export_config(self) -> None:
        """导出配置"""
        filepath = filedialog.asksaveasfilename(
            title="导出配置",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            defaultextension=".json"
        )
        
        if filepath:
            try:
                values = self._get_current_values()
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(values, f, ensure_ascii=False, indent=2)
                
                self.status_var.set(f"配置已导出: {filepath}")
            except Exception as e:
                messagebox.showerror("导出失败", f"导出配置时发生错误:\n{str(e)}")
    
    def _import_config(self) -> None:
        """导入配置"""
        filepath = filedialog.askopenfilename(
            title="导入配置",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    values = json.load(f)
                
                # 应用到表单
                for field_name, value in values.items():
                    if field_name in self._variables:
                        try:
                            self._variables[field_name].set(value)
                        except Exception as e:
                            logger.warning(f"应用字段{field_name}失败: {e}")
                
                self.status_var.set(f"配置已导入: {filepath}")
            except Exception as e:
                messagebox.showerror("导入失败", f"导入配置时发生错误:\n{str(e)}")
    
    def _save_profile(self) -> None:
        """保存配置方案"""
        dialog = tk.Toplevel(self)
        dialog.title("保存配置方案")
        dialog.geometry("300x150")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        
        ttk.Label(dialog, text="方案名称:").pack(fill=tk.X, padx=10, pady=10)
        
        name_var = tk.StringVar()
        name_entry = ttk.Entry(dialog, textvariable=name_var)
        name_entry.pack(fill=tk.X, padx=10, pady=5)
        name_entry.focus()
        
        def on_confirm():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("警告", "请输入方案名称")
                return
            
            values = self._get_current_values()
            self._config_profiles[name] = {
                'values': values,
                'created_at': datetime.now().isoformat()
            }
            
            self.status_var.set(f"配置方案已保存: {name}")
            dialog.destroy()
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="确定", command=on_confirm).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
