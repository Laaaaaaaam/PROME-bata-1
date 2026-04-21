"""
P0-pre-1 数据样本收集脚本

基于现有代码中的数据结构定义，生成代表性样本数据
包含：ActionResult样本（成功+失败各10条）
      ExecutionLog样本（成功+失败各10条）
      ActionEdge样本（20条）
"""

import json
import os
from datetime import datetime, timezone
from uuid import uuid4

# 确保样本目录存在
SAMPLE_DIR = "data/samples"
os.makedirs(SAMPLE_DIR, exist_ok=True)


def generate_action_result_samples():
    """生成ActionResult样本（10条成功+10条失败）"""
    
    samples = []
    
    # 10条成功样本
    success_cases = [
        {"skill": "click_element", "scenario": "UI点击"},
        {"skill": "type_text", "scenario": "文本输入"},
        {"skill": "navigate_page", "scenario": "页面导航"},
        {"skill": "select_option", "scenario": "下拉选择"},
        {"skill": "submit_form", "scenario": "表单提交"},
        {"skill": "open_file", "scenario": "文件打开"},
        {"skill": "drag_drop", "scenario": "拖拽操作"},
        {"skill": "scroll_page", "scenario": "页面滚动"},
        {"skill": "wait_element", "scenario": "等待元素"},
        {"skill": "extract_data", "scenario": "数据提取"},
    ]
    
    for i, case in enumerate(success_cases):
        samples.append({
            "success": True,
            "message": f"{case['scenario']}执行成功",
            "before_state_id": f"state_{i:04d}_before",
            "after_state_id": f"state_{i:04d}_after",
            "execution_time_ms": 150.0 + i * 50.0,
            "retry_count": 0,
            "metadata": {
                "skill_name": case["skill"],
                "scenario": case["scenario"],
                "sample_type": "success"
            }
        })
    
    # 10条失败样本（不同错误类型）
    failure_cases = [
        {"error": "元素未找到", "type": "not_found"},
        {"error": "操作超时", "type": "timeout"},
        {"error": "参数格式错误", "type": "parameter_error"},
        {"error": "权限不足", "type": "permission_error"},
        {"error": "网络连接失败", "type": "network_error"},
        {"error": "资源不可用", "type": "resource_error"},
        {"error": "状态不一致", "type": "state_error"},
        {"error": "执行异常", "type": "execution_error"},
        {"error": "元素被遮挡", "type": "not_found"},
        {"error": "响应超时", "type": "timeout"},
    ]
    
    for i, case in enumerate(failure_cases):
        samples.append({
            "success": False,
            "message": f"{case['error']}",
            "before_state_id": f"state_{10+i:04d}_before",
            "after_state_id": None,
            "execution_time_ms": 5000.0 + i * 1000.0,
            "retry_count": i % 3,
            "metadata": {
                "error_type": case["type"],
                "error_message": case["error"],
                "sample_type": "failure"
            }
        })
    
    output_path = os.path.join(SAMPLE_DIR, "action_result_samples.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2, ensure_ascii=False)
    
    print(f"已生成 {len(samples)} 条ActionResult样本 -> {output_path}")
    return samples


def generate_execution_log_samples():
    """生成ExecutionLog样本（10条成功+10条失败）"""
    
    samples = []
    
    # 10条成功样本
    success_cases = [
        {"action": "click_button", "expected": "按钮被点击", "actual": "按钮成功点击"},
        {"action": "input_text", "expected": "文本已输入", "actual": "文本成功输入到输入框"},
        {"action": "navigate_url", "expected": "页面加载完成", "actual": "页面成功加载"},
        {"action": "select_item", "expected": "选项已选中", "actual": "选项成功选中"},
        {"action": "submit_data", "expected": "数据提交成功", "actual": "服务器返回成功响应"},
        {"action": "read_file", "expected": "文件内容读取", "actual": "文件内容成功读取"},
        {"action": "move_element", "expected": "元素移动完成", "actual": "元素成功移动到目标位置"},
        {"action": "scroll_view", "expected": "视图滚动完成", "actual": "视图成功滚动到目标位置"},
        {"action": "wait_timeout", "expected": "等待元素出现", "actual": "元素成功出现"},
        {"action": "parse_response", "expected": "响应解析完成", "actual": "JSON解析成功"},
    ]
    
    for i, case in enumerate(success_cases):
        samples.append({
            "log_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pre_state": {
                "state_id": f"exec_state_{i:04d}_pre",
                "features": {"page_url": f"https://example.com/page/{i}", "element_count": 10 + i}
            },
            "action": {
                "action_id": str(uuid4()),
                "skill_name": case["action"],
                "parameters": {"target": f"element_{i}"}
            },
            "expected_outcome": case["expected"],
            "actual_feedback": {"status": "success", "details": case["actual"]},
            "post_state": {
                "state_id": f"exec_state_{i:04d}_post",
                "features": {"page_url": f"https://example.com/page/{i}", "element_count": 11 + i}
            },
            "success": True,
            "error_delta": None,
            "metadata": {
                "sample_type": "success",
                "scenario": case["action"]
            }
        })
    
    # 10条失败样本
    failure_cases = [
        {"action": "click_hidden", "expected": "元素被点击", "actual": "元素不可见", "error": "元素被其他层遮挡"},
        {"action": "input_disabled", "expected": "文本已输入", "actual": "输入框已禁用", "error": "输入框处于禁用状态"},
        {"action": "navigate_404", "expected": "页面加载完成", "actual": "404错误", "error": "目标页面不存在"},
        {"action": "select_missing", "expected": "选项已选中", "actual": "选项不存在", "error": "下拉列表中无该选项"},
        {"action": "submit_invalid", "expected": "数据提交成功", "actual": "验证失败", "error": "表单数据验证失败"},
        {"action": "read_locked", "expected": "文件内容读取", "actual": "文件被锁定", "error": "文件正在被其他进程占用"},
        {"action": "move_invalid", "expected": "元素移动完成", "actual": "目标位置无效", "error": "目标位置超出容器范围"},
        {"action": "scroll_boundary", "expected": "视图滚动完成", "actual": "已达边界", "error": "已到达滚动边界"},
        {"action": "wait_expired", "expected": "等待元素出现", "actual": "等待超时", "error": "超时时间内元素未出现"},
        {"action": "parse_malformed", "expected": "响应解析完成", "actual": "解析失败", "error": "响应格式不符合JSON规范"},
    ]
    
    for i, case in enumerate(failure_cases):
        samples.append({
            "log_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pre_state": {
                "state_id": f"exec_state_{10+i:04d}_pre",
                "features": {"page_url": f"https://example.com/page/{10+i}", "element_count": 5 + i}
            },
            "action": {
                "action_id": str(uuid4()),
                "skill_name": case["action"],
                "parameters": {"target": f"element_{10+i}"}
            },
            "expected_outcome": case["expected"],
            "actual_feedback": {"status": "failure", "details": case["actual"], "error": case["error"]},
            "post_state": {
                "state_id": f"exec_state_{10+i:04d}_post",
                "features": {"page_url": f"https://example.com/page/{10+i}", "element_count": 5 + i}
            },
            "success": False,
            "error_delta": case["error"],
            "metadata": {
                "sample_type": "failure",
                "scenario": case["action"],
                "error_type": case["error"]
            }
        })
    
    output_path = os.path.join(SAMPLE_DIR, "execution_log_samples.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2, ensure_ascii=False)
    
    print(f"已生成 {len(samples)} 条ExecutionLog样本 -> {output_path}")
    return samples


def generate_action_edge_samples():
    """生成ActionEdge样本（20条）"""
    
    samples = []
    
    edge_cases = [
        # 成功探索的边（高奖励）
        {"from": "start_page", "to": "login_page", "action": "click_login_btn", "reward": 0.8, "visits": 15},
        {"from": "login_page", "to": "dashboard", "action": "submit_login", "reward": 0.9, "visits": 20},
        {"from": "dashboard", "to": "profile_page", "action": "click_profile", "reward": 0.7, "visits": 10},
        {"from": "profile_page", "to": "edit_profile", "action": "click_edit_btn", "reward": 0.6, "visits": 8},
        {"from": "edit_profile", "to": "profile_page", "action": "save_profile", "reward": 0.85, "visits": 12},
        {"from": "dashboard", "to": "settings_page", "action": "click_settings", "reward": 0.5, "visits": 6},
        {"from": "settings_page", "to": "dashboard", "action": "back_to_dashboard", "reward": 0.4, "visits": 5},
        {"from": "dashboard", "to": "search_results", "action": "execute_search", "reward": 0.75, "visits": 25},
        {"from": "search_results", "to": "detail_page", "action": "click_result", "reward": 0.65, "visits": 18},
        {"from": "detail_page", "to": "search_results", "action": "back_to_search", "reward": 0.3, "visits": 15},
        
        # 失败的边（低奖励/负奖励）
        {"from": "start_page", "to": "error_page", "action": "click_invalid_link", "reward": -0.5, "visits": 3},
        {"from": "login_page", "to": "login_page", "action": "submit_wrong_pwd", "reward": -0.8, "visits": 10},
        {"from": "dashboard", "to": "error_403", "action": "access_forbidden", "reward": -0.9, "visits": 2},
        {"from": "settings_page", "to": "settings_page", "action": "save_invalid_config", "reward": -0.6, "visits": 4},
        {"from": "search_results", "to": "search_results", "action": "click_deleted_item", "reward": -0.4, "visits": 6},
        
        # 未探索的边
        {"from": "dashboard", "to": None, "action": "explore_new_feature", "reward": 0.0, "visits": 0},
        {"from": "profile_page", "to": None, "action": "try_export_data", "reward": 0.0, "visits": 0},
        {"from": "settings_page", "to": None, "action": "reset_all_settings", "reward": 0.0, "visits": 0},
        {"from": "detail_page", "to": None, "action": "share_to_external", "reward": 0.0, "visits": 0},
        {"from": "search_results", "to": None, "action": "export_search_results", "reward": 0.0, "visits": 0},
    ]
    
    for i, case in enumerate(edge_cases):
        samples.append({
            "edge_id": f"edge_{i:04d}",
            "from_state_id": case["from"],
            "to_state_id": case["to"],
            "action": {
                "skill_name": case["action"],
                "parameters": {}
            },
            "aqs": case["reward"] * 0.8,
            "risk_score": abs(case["reward"]) * 0.3 if case["reward"] < 0 else 0.1,
            "info_gain": 0.0 if case["visits"] > 0 else 0.9,
            "execution_time": 1.0 + i * 0.1,
            "visits": case["visits"],
            "avg_reward": case["reward"],
            "metadata": {
                "is_unexplored": case["visits"] == 0,
                "scenario": case["action"]
            }
        })
    
    output_path = os.path.join(SAMPLE_DIR, "action_edge_samples.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2, ensure_ascii=False)
    
    print(f"已生成 {len(samples)} 条ActionEdge样本 -> {output_path}")
    return samples


if __name__ == "__main__":
    print("=" * 60)
    print("P0-pre-1: 数据样本收集")
    print("=" * 60)
    
    ar_samples = generate_action_result_samples()
    print()
    
    el_samples = generate_execution_log_samples()
    print()
    
    ae_samples = generate_action_edge_samples()
    print()
    
    print("=" * 60)
    print("样本收集完成！")
    print(f"  ActionResult: {len(ar_samples)} 条 (成功:{sum(1 for s in ar_samples if s['success'])}, 失败:{sum(1 for s in ar_samples if not s['success'])})")
    print(f"  ExecutionLog: {len(el_samples)} 条 (成功:{sum(1 for s in el_samples if s['success'])}, 失败:{sum(1 for s in el_samples if not s['success'])})")
    print(f"  ActionEdge:   {len(ae_samples)} 条 (已探索:{sum(1 for s in ae_samples if s['visits'] > 0)}, 未探索:{sum(1 for s in ae_samples if s['visits'] == 0)})")
    print("=" * 60)
