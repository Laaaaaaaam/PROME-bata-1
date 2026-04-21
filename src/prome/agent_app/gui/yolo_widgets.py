"""
YOLO GUI组件

提供YOLO标注和训练相关的UI组件
"""

import json
import os
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import logging

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox, filedialog
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    logger.warning("tkinter未安装，YOLO GUI不可用")


class YOLODatasetWidget(ttk.Frame):
    """YOLO数据集管理组件"""
    
    def __init__(self, parent, on_dataset_select: Optional[Callable] = None):
        super().__init__(parent)
        
        self._on_dataset_select = on_dataset_select
        self._datasets: List[Dict] = []
        
        self._create_widgets()
        self._load_datasets()
    
    def _create_widgets(self) -> None:
        create_frame = ttk.LabelFrame(self, text="创建数据集")
        create_frame.pack(fill=tk.X, padx=5, pady=5)
        
        name_frame = ttk.Frame(create_frame)
        name_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(name_frame, text="名称:").pack(side=tk.LEFT)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(name_frame, textvariable=self.name_var, width=20)
        self.name_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        class_frame = ttk.Frame(create_frame)
        class_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(class_frame, text="类别:").pack(side=tk.LEFT)
        self.classes_var = tk.StringVar()
        self.classes_entry = ttk.Entry(class_frame, textvariable=self.classes_var, width=20)
        self.classes_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Label(class_frame, text="(逗号分隔)").pack(side=tk.LEFT)
        
        btn_frame = ttk.Frame(create_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        create_btn = ttk.Button(btn_frame, text="创建数据集", command=self._create_dataset)
        create_btn.pack(side=tk.LEFT, padx=5)
        
        refresh_btn = ttk.Button(btn_frame, text="刷新", command=self._load_datasets)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        list_frame = ttk.LabelFrame(self, text="数据集列表")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ("name", "images", "labels", "classes")
        self.dataset_tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        
        self.dataset_tree.heading("name", text="名称")
        self.dataset_tree.heading("images", text="图片数")
        self.dataset_tree.heading("labels", text="标注数")
        self.dataset_tree.heading("classes", text="类别数")
        
        # 使用自适应列宽
        self.dataset_tree.column("name", width=150, minwidth=100, stretch=True)
        self.dataset_tree.column("images", width=80, minwidth=60, stretch=False)
        self.dataset_tree.column("labels", width=80, minwidth=60, stretch=False)
        self.dataset_tree.column("classes", width=80, minwidth=60, stretch=False)
        
        self.dataset_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.dataset_tree.bind("<<TreeviewSelect>>", self._on_select)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.dataset_tree.yview)
        self.dataset_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _load_datasets(self) -> None:
        self.dataset_tree.delete(*self.dataset_tree.get_children())
        self._datasets = []
        
        datasets_dir = Path("data/yolo/datasets")
        if not datasets_dir.exists():
            return
        
        for ds_dir in datasets_dir.iterdir():
            if ds_dir.is_dir() and (ds_dir / "dataset.yaml").exists():
                images_dir = ds_dir / "images"
                labels_dir = ds_dir / "labels"
                
                img_count = len(list(images_dir.glob("*"))) if images_dir.exists() else 0
                label_count = len(list(labels_dir.glob("*.txt"))) if labels_dir.exists() else 0
                
                classes = []
                try:
                    yaml_content = (ds_dir / "dataset.yaml").read_text()
                    for line in yaml_content.split("\n"):
                        if line.startswith("names:"):
                            names_part = line.split(":", 1)[1].strip()
                            if names_part.startswith("["):
                                classes = json.loads(names_part.replace("'", '"'))
                            break
                except Exception:
                    logger.warning("YAML解析失败", exc_info=True)
                
                self._datasets.append({
                    "name": ds_dir.name,
                    "image_count": img_count,
                    "label_count": label_count,
                    "classes": classes,
                })
                
                self.dataset_tree.insert(
                    "",
                    tk.END,
                    values=(
                        ds_dir.name,
                        img_count,
                        label_count,
                        len(classes),
                    ),
                )
    
    def _create_dataset(self) -> None:
        name = self.name_var.get().strip()
        classes = self.classes_var.get().strip()
        
        if not name:
            messagebox.showerror("错误", "请输入数据集名称")
            return
        
        if not classes:
            messagebox.showerror("错误", "请输入至少一个类别")
            return
        
        try:
            from prome.admin.yolo_annotator import Annotator
            annotator = Annotator()
            class_list = [c.strip() for c in classes.split(",") if c.strip()]
            annotator.create_dataset(name, class_list)
            
            messagebox.showinfo("成功", f"数据集 '{name}' 创建成功")
            self.name_var.set("")
            self.classes_var.set("")
            self._load_datasets()
        except Exception as e:
            messagebox.showerror("错误", f"创建失败: {e}")
    
    def _on_select(self, event) -> None:
        selection = self.dataset_tree.selection()
        if selection and self._on_dataset_select:
            item = self.dataset_tree.item(selection[0])
            name = item["values"][0]
            for ds in self._datasets:
                if ds["name"] == name:
                    self._on_dataset_select(ds)
                    break
    
    def get_selected_dataset(self) -> Optional[Dict]:
        selection = self.dataset_tree.selection()
        if selection:
            item = self.dataset_tree.item(selection[0])
            name = item["values"][0]
            for ds in self._datasets:
                if ds["name"] == name:
                    return ds
        return None


class YOLOUploadWidget(ttk.Frame):
    """YOLO图片上传组件"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._current_dataset: Optional[str] = None
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        info_frame = ttk.LabelFrame(self, text="当前数据集")
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.dataset_label = ttk.Label(info_frame, text="未选择数据集")
        self.dataset_label.pack(padx=5, pady=5)
        
        upload_frame = ttk.LabelFrame(self, text="上传图片")
        upload_frame.pack(fill=tk.X, padx=5, pady=5)
        
        btn_frame = ttk.Frame(upload_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        select_btn = ttk.Button(btn_frame, text="选择图片...", command=self._select_images)
        select_btn.pack(side=tk.LEFT, padx=5)
        
        upload_btn = ttk.Button(btn_frame, text="上传", command=self._upload_images)
        upload_btn.pack(side=tk.LEFT, padx=5)
        
        self.images_label = ttk.Label(upload_frame, text="已选择: 0 张图片")
        self.images_label.pack(padx=5, pady=2)
        
        self._selected_files: List[str] = []
        
        open_frame = ttk.Frame(self)
        open_frame.pack(fill=tk.X, padx=5, pady=5)
        
        open_btn = ttk.Button(open_frame, text="打开标注工具", command=self._open_annotator)
        open_btn.pack(side=tk.LEFT, padx=5)
    
    def set_dataset(self, dataset: Optional[Dict]) -> None:
        if dataset:
            self._current_dataset = dataset["name"]
            classes = dataset.get("classes", [])
            self.dataset_label.config(
                text=f"数据集: {dataset['name']} ({len(classes)} 类, {dataset['image_count']} 图片)"
            )
        else:
            self._current_dataset = None
            self.dataset_label.config(text="未选择数据集")
    
    def _select_images(self) -> None:
        if not self._current_dataset:
            messagebox.showwarning("警告", "请先选择数据集")
            return
        
        files = filedialog.askopenfilenames(
            title="选择图片",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.gif *.bmp *.webp"),
                ("所有文件", "*.*"),
            ],
        )
        
        if files:
            self._selected_files = list(files)
            self.images_label.config(text=f"已选择: {len(files)} 张图片")
    
    def _upload_images(self) -> None:
        if not self._current_dataset:
            messagebox.showwarning("警告", "请先选择数据集")
            return
        
        if not self._selected_files:
            messagebox.showwarning("警告", "请先选择图片")
            return
        
        try:
            import requests
            import base64
            
            success = 0
            failed = 0
            
            for file_path in self._selected_files:
                try:
                    with open(file_path, "rb") as f:
                        files = {"file": (os.path.basename(file_path), f)}
                        data = {"dataset": self._current_dataset}
                        
                        resp = requests.post(
                            "http://localhost:8000/admin/yolo/upload",
                            files=files,
                            data=data,
                        )
                        
                        if resp.status_code == 200:
                            success += 1
                        else:
                            failed += 1
                except Exception as e:
                    failed += 1
                    logger.error(f"上传失败 {file_path}: {e}")
            
            messagebox.showinfo("上传完成", f"成功: {success}, 失败: {failed}")
            self._selected_files = []
            self.images_label.config(text="已选择: 0 张图片")
            
        except ImportError:
            messagebox.showerror("错误", "需要安装 requests 库")
        except Exception as e:
            messagebox.showerror("错误", f"上传失败: {e}")
    
    def _open_annotator(self) -> None:
        if not self._current_dataset:
            messagebox.showwarning("警告", "请先选择数据集")
            return
        
        webbrowser.open(f"http://localhost:8000/admin/yolo")


class YOLOTrainingWidget(ttk.Frame):
    """YOLO训练控制组件"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._current_dataset: Optional[str] = None
        self._current_task_id: Optional[str] = None
        self._is_training = False
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        config_frame = ttk.LabelFrame(self, text="训练配置")
        config_frame.pack(fill=tk.X, padx=5, pady=5)
        
        epochs_frame = ttk.Frame(config_frame)
        epochs_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(epochs_frame, text="训练轮数:").pack(side=tk.LEFT)
        self.epochs_var = tk.StringVar(value="50")
        self.epochs_spin = ttk.Spinbox(
            epochs_frame,
            from_=1,
            to=500,
            textvariable=self.epochs_var,
            width=10,
        )
        self.epochs_spin.pack(side=tk.LEFT, padx=5)
        
        imgsz_frame = ttk.Frame(config_frame)
        imgsz_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(imgsz_frame, text="图片尺寸:").pack(side=tk.LEFT)
        self.imgsz_var = tk.StringVar(value="640")
        self.imgsz_combo = ttk.Combobox(
            imgsz_frame,
            textvariable=self.imgsz_var,
            values=["320", "416", "512", "640", "1280"],
            width=10,
        )
        self.imgsz_combo.pack(side=tk.LEFT, padx=5)
        
        base_frame = ttk.Frame(config_frame)
        base_frame.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(base_frame, text="基础模型:").pack(side=tk.LEFT)
        self.base_var = tk.StringVar(value="yolov8n.pt")
        self.base_combo = ttk.Combobox(
            base_frame,
            textvariable=self.base_var,
            values=["yolov8n.pt", "yolov8s.pt", "yolov8m.pt", "yolov8l.pt"],
            width=15,
        )
        self.base_combo.pack(side=tk.LEFT, padx=5)
        
        control_frame = ttk.LabelFrame(self, text="训练控制")
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.start_btn = ttk.Button(btn_frame, text="开始训练", command=self._start_training)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="停止训练", command=self._stop_training, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        refresh_btn = ttk.Button(btn_frame, text="刷新状态", command=self._refresh_status)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        progress_frame = ttk.LabelFrame(self, text="训练进度")
        progress_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
        )
        self.progress_bar.pack(fill=tk.X, padx=5, pady=5)
        
        self.status_label = ttk.Label(progress_frame, text="就绪")
        self.status_label.pack(padx=5)
        
        self.task_label = ttk.Label(progress_frame, text="")
        self.task_label.pack(padx=5)
        
        runs_frame = ttk.LabelFrame(self, text="训练记录")
        runs_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ("task_id", "status", "model")
        self.runs_tree = ttk.Treeview(runs_frame, columns=columns, show="headings")
        
        self.runs_tree.heading("task_id", text="任务ID")
        self.runs_tree.heading("status", text="状态")
        self.runs_tree.heading("model", text="模型")
        
        # 使用自适应列宽
        self.runs_tree.column("task_id", width=150, minwidth=100, stretch=True)
        self.runs_tree.column("status", width=100, minwidth=80, stretch=False)
        self.runs_tree.column("model", width=100, minwidth=80, stretch=False)
        
        self.runs_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        runs_btn_frame = ttk.Frame(runs_frame)
        runs_btn_frame.pack(fill=tk.X, padx=5, pady=2)
        
        download_btn = ttk.Button(runs_btn_frame, text="下载模型", command=self._download_model)
        download_btn.pack(side=tk.LEFT, padx=5)
        
        delete_btn = ttk.Button(runs_btn_frame, text="删除记录", command=self._delete_run)
        delete_btn.pack(side=tk.LEFT, padx=5)
    
    def set_dataset(self, dataset: Optional[Dict]) -> None:
        if dataset:
            self._current_dataset = dataset["name"]
        else:
            self._current_dataset = None
        self._refresh_status()
    
    def _start_training(self) -> None:
        if not self._current_dataset:
            messagebox.showwarning("警告", "请先选择数据集")
            return
        
        if self._is_training:
            messagebox.showwarning("警告", "训练正在进行中")
            return
        
        try:
            import requests
            
            data = {
                "dataset": self._current_dataset,
                "epochs": int(self.epochs_var.get()),
                "imgsz": int(self.imgsz_var.get()),
                "base": self.base_var.get(),
            }
            
            resp = requests.post(
                "http://localhost:8000/admin/yolo/train",
                data=data,
            )
            
            if resp.status_code == 200:
                result = resp.json()
                self._current_task_id = result["task_id"]
                self._is_training = True
                
                self.start_btn.config(state=tk.DISABLED)
                self.stop_btn.config(state=tk.NORMAL)
                self.status_label.config(text="训练中...")
                self.task_label.config(text=f"任务ID: {self._current_task_id}")
                
                self._start_progress_monitor()
            elif resp.status_code == 409:
                messagebox.showwarning("警告", "已有训练任务正在运行")
            else:
                messagebox.showerror("错误", f"启动失败: {resp.text}")
                
        except Exception as e:
            messagebox.showerror("错误", f"启动失败: {e}")
    
    def _stop_training(self) -> None:
        try:
            import requests
            
            resp = requests.post("http://localhost:8000/admin/yolo/train/stop")
            
            if resp.status_code == 200:
                self._is_training = False
                self.start_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.DISABLED)
                self.status_label.config(text="已停止")
        except Exception as e:
            messagebox.showerror("错误", f"停止失败: {e}")
    
    def _start_progress_monitor(self) -> None:
        def monitor():
            import requests
            import time
            
            while self._is_training:
                try:
                    resp = requests.get("http://localhost:8000/admin/yolo/train/status")
                    if resp.status_code == 200:
                        data = resp.json()
                        if not data.get("is_training"):
                            self._is_training = False
                            self.after(0, lambda: self.start_btn.config(state=tk.NORMAL))
                            self.after(0, lambda: self.stop_btn.config(state=tk.DISABLED))
                            self.after(0, lambda: self.status_label.config(text="训练完成"))
                            self.after(0, self._refresh_status)
                            break
                except Exception:
                    pass
                
                time.sleep(2)
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
    
    def _refresh_status(self) -> None:
        try:
            import requests
            
            resp = requests.get("http://localhost:8000/admin/yolo/train/status")
            if resp.status_code == 200:
                data = resp.json()
                self._is_training = data.get("is_training", False)
                
                if self._is_training:
                    self.start_btn.config(state=tk.DISABLED)
                    self.stop_btn.config(state=tk.NORMAL)
                    self.status_label.config(text="训练中...")
                    self.task_label.config(text=f"任务ID: {data.get('task_id')}")
                else:
                    self.start_btn.config(state=tk.NORMAL)
                    self.stop_btn.config(state=tk.DISABLED)
            
            resp = requests.get("http://localhost:8000/admin/yolo/runs")
            if resp.status_code == 200:
                runs = resp.json()
                self.runs_tree.delete(*self.runs_tree.get_children())
                
                for run in runs:
                    status = "已完成" if run.get("has_model") else "无模型"
                    model = "✓" if run.get("has_model") else "-"
                    
                    self.runs_tree.insert(
                        "",
                        tk.END,
                        values=(run["task_id"], status, model),
                    )
                    
        except Exception as e:
            logger.error(f"刷新状态失败: {e}")
    
    def _download_model(self) -> None:
        selection = self.runs_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请选择一条训练记录")
            return
        
        item = self.runs_tree.item(selection[0])
        task_id = item["values"][0]
        
        url = f"http://localhost:8000/admin/yolo/runs/{task_id}/model"
        webbrowser.open(url)
    
    def _delete_run(self) -> None:
        selection = self.runs_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请选择一条训练记录")
            return
        
        item = self.runs_tree.item(selection[0])
        task_id = item["values"][0]
        
        if not messagebox.askyesno("确认", f"确定要删除训练记录 {task_id} 吗？"):
            return
        
        try:
            import requests
            
            resp = requests.delete(f"http://localhost:8000/admin/yolo/runs/{task_id}")
            
            if resp.status_code == 200:
                messagebox.showinfo("成功", "删除成功")
                self._refresh_status()
            else:
                messagebox.showerror("错误", f"删除失败: {resp.text}")
        except Exception as e:
            messagebox.showerror("错误", f"删除失败: {e}")


class YOLOMainWidget(ttk.Frame):
    """YOLO主组件 - 整合数据集、上传和训练"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        dataset_frame = ttk.Frame(notebook)
        notebook.add(dataset_frame, text="数据集管理")
        
        self.dataset_widget = YOLODatasetWidget(
            dataset_frame,
            on_dataset_select=self._on_dataset_select,
        )
        self.dataset_widget.pack(fill=tk.BOTH, expand=True)
        
        upload_frame = ttk.Frame(notebook)
        notebook.add(upload_frame, text="图片上传")
        
        self.upload_widget = YOLOUploadWidget(upload_frame)
        self.upload_widget.pack(fill=tk.BOTH, expand=True)
        
        train_frame = ttk.Frame(notebook)
        notebook.add(train_frame, text="模型训练")
        
        self.train_widget = YOLOTrainingWidget(train_frame)
        self.train_widget.pack(fill=tk.BOTH, expand=True)
        
        info_frame = ttk.LabelFrame(self, text="使用说明")
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        info_text = """使用流程:
1. 在"数据集管理"中创建数据集并选择
2. 在"图片上传"中上传游戏截图
3. 点击"打开标注工具"进行标注
4. 在"模型训练"中启动训练
5. 训练完成后下载模型"""
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT)
        info_label.pack(padx=10, pady=5)
    
    def _on_dataset_select(self, dataset: Dict) -> None:
        self.upload_widget.set_dataset(dataset)
        self.train_widget.set_dataset(dataset)
