"""
知识蒸馏实验 - L0 测试文档生成器

生成模拟的 L0 日志数据，用于测试蒸馏模块的端到端功能。
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict


def generate_l0_test_docs() -> List[Dict]:
    """
    生成模拟的 L0 日志文档
    
    包含多种场景：
    - 成功探索（宝箱房间、迷宫、战斗）
    - 失败探索（陷阱房间、资源耗尽、超时）
    - 边界情况（空房间、多入口）
    """
    base_time = datetime(2026, 4, 18, 10, 0, 0)
    docs = []
    
    # 场景1：宝箱房间探索 - 成功
    docs.append({
        "id": "l0_001_treasure_success",
        "state_id": "state_treasure_001",
        "timestamp": (base_time + timedelta(minutes=1)).isoformat(),
        "app_name": "treasure_room",
        "env": ["treasure_room", "windows"],
        "content": "玩家进入宝箱房间，观察到房间中央有一个金色宝箱。玩家先检查了房间四个角落，确认没有陷阱后，走到宝箱前，使用钥匙打开宝箱，获得50金币和一件稀有装备。整个过程耗时45秒。",
        "action": {"type": "explore", "steps": ["check_corners", "approach_chest", "use_key", "collect_loot"]},
        "success": True,
    })
    
    # 场景2：宝箱房间探索 - 失败（直接打开触发陷阱）
    docs.append({
        "id": "l0_002_treasure_fail",
        "state_id": "state_treasure_002",
        "timestamp": (base_time + timedelta(minutes=5)).isoformat(),
        "app_name": "treasure_room",
        "env": ["treasure_room", "windows"],
        "content": "玩家进入宝箱房间后，直接走向宝箱并尝试打开。触发隐藏陷阱，受到30点伤害，宝箱自动消失。玩家未能获得任何奖励。",
        "action": {"type": "explore", "steps": ["approach_chest", "try_open"]},
        "success": False,
        "error": "触发陷阱：未先检查房间安全",
    })
    
    # 场景3：迷宫探索 - 成功
    docs.append({
        "id": "l0_003_maze_success",
        "state_id": "state_maze_001",
        "timestamp": (base_time + timedelta(minutes=10)).isoformat(),
        "app_name": "maze",
        "env": ["maze", "windows"],
        "content": "玩家进入迷宫，采用左手贴墙策略（始终沿着左侧墙壁前进）。遇到岔路口时优先选择左侧通道。在第三个岔路口发现隐藏的补给点，获得药水和地图碎片。最终在15分钟内找到出口。",
        "action": {"type": "navigate", "steps": ["left_wall_follow", "check_fork_left", "find_supply", "reach_exit"]},
        "success": True,
    })
    
    # 场景4：迷宫探索 - 失败（随机游走）
    docs.append({
        "id": "l0_004_maze_fail",
        "state_id": "state_maze_002",
        "timestamp": (base_time + timedelta(minutes=15)).isoformat(),
        "app_name": "maze",
        "env": ["maze", "windows"],
        "content": "玩家进入迷宫后采用随机游走策略，没有固定方向。在迷宫中来回走了20分钟，多次经过相同路口但没有标记。最终因超时被强制退出，未找到出口。",
        "action": {"type": "navigate", "steps": ["random_walk", "revisit_same_spot", "timeout"]},
        "success": False,
        "error": "超时退出：缺乏系统性的探索策略",
    })
    
    # 场景5：战斗场景 - 成功
    docs.append({
        "id": "l0_005_combat_success",
        "state_id": "state_combat_001",
        "timestamp": (base_time + timedelta(minutes=20)).isoformat(),
        "app_name": "combat",
        "env": ["combat", "windows"],
        "content": "遭遇精英怪物。玩家先使用防御技能提升护甲，然后观察怪物攻击模式。发现怪物每3次攻击后有2秒硬直。利用硬直窗口集中输出，配合药水回复，在20回合内击败怪物。剩余HP 65%。",
        "action": {"type": "combat", "steps": ["buff_defense", "observe_pattern", "exploit_opening", "heal_and_attack"]},
        "success": True,
    })
    
    # 场景6：战斗场景 - 失败（无策略对攻）
    docs.append({
        "id": "l0_006_combat_fail",
        "state_id": "state_combat_002",
        "timestamp": (base_time + timedelta(minutes=25)).isoformat(),
        "app_name": "combat",
        "env": ["combat", "windows"],
        "content": "遭遇精英怪物后，玩家直接开始攻击，没有使用任何防御或观察策略。怪物攻击力高，玩家HP快速下降。在第8回合HP归零，战斗失败。",
        "action": {"type": "combat", "steps": ["direct_attack", "no_defense", "hp_depleted"]},
        "success": False,
        "error": "HP归零：缺乏防御准备和攻击节奏管理",
    })
    
    # 场景7：商店场景 - 成功
    docs.append({
        "id": "l0_007_shop_success",
        "state_id": "state_shop_001",
        "timestamp": (base_time + timedelta(minutes=30)).isoformat(),
        "app_name": "shop",
        "env": ["shop", "windows"],
        "content": "玩家进入商店，先查看所有商品价格并与自身需求对比。发现一把攻击力+5的剑售价80金币，玩家当前有100金币。购买剑后剩余20金币，同时发现一瓶药水售价15金币，选择保留金币不购买。",
        "action": {"type": "trade", "steps": ["browse_all", "compare_needs", "buy_sword", "save_gold"]},
        "success": True,
    })
    
    # 场景8：商店场景 - 失败（冲动消费）
    docs.append({
        "id": "l0_008_shop_fail",
        "state_id": "state_shop_002",
        "timestamp": (base_time + timedelta(minutes=35)).isoformat(),
        "app_name": "shop",
        "env": ["shop", "windows"],
        "content": "玩家进入商店后看到第一件商品就立即购买，花费90金币。之后发现后面有更需要的装备但金币不足。最终只获得了一件性价比低的物品。",
        "action": {"type": "trade", "steps": ["buy_first_item", "no_budget_planning", "regret"]},
        "success": False,
        "error": "资源分配不当：未浏览全部商品就冲动消费",
    })
    
    # 场景9：空房间探索
    docs.append({
        "id": "l0_009_empty_room",
        "state_id": "state_empty_001",
        "timestamp": (base_time + timedelta(minutes=40)).isoformat(),
        "app_name": "empty_room",
        "env": ["empty_room", "windows"],
        "content": "玩家进入房间，环顾四周，发现房间内没有任何物品或交互对象。房间只有四面白墙和一个出口。玩家直接离开，耗时5秒。",
        "action": {"type": "explore", "steps": ["look_around", "find_nothing", "leave"]},
        "success": True,
    })
    
    # 场景10：多入口房间
    docs.append({
        "id": "l0_010_multi_entrance",
        "state_id": "state_multi_001",
        "timestamp": (base_time + timedelta(minutes=45)).isoformat(),
        "app_name": "multi_entrance",
        "env": ["multi_entrance", "windows"],
        "content": "玩家到达一个有3个入口的房间。先探索了最左边的入口，发现是一条死路但墙上有线索。然后探索中间入口，发现通往宝箱。最后探索右边入口，发现是通往下一层的通道。玩家选择了先拿宝箱再进入下一层。",
        "action": {"type": "explore", "steps": ["try_left_dead_end", "try_middle_chest", "try_right_exit", "choose_chest_then_exit"]},
        "success": True,
    })
    
    # 场景11：资源管理 - 成功
    docs.append({
        "id": "l0_011_resource_success",
        "state_id": "state_resource_001",
        "timestamp": (base_time + timedelta(minutes=50)).isoformat(),
        "app_name": "resource_mgmt",
        "env": ["resource_mgmt", "windows"],
        "content": "玩家当前HP 40/100，药水2瓶，金币30。进入危险区域前，先使用1瓶药水将HP恢复到70。保留1瓶药水应对紧急情况。用金币购买了临时护盾，安全通过危险区域。",
        "action": {"type": "resource_mgmt", "steps": ["assess_resources", "use_potion", "buy_shield", "pass_safely"]},
        "success": True,
    })
    
    # 场景12：资源管理 - 失败（资源耗尽）
    docs.append({
        "id": "l0_012_resource_fail",
        "state_id": "state_resource_002",
        "timestamp": (base_time + timedelta(minutes=55)).isoformat(),
        "app_name": "resource_mgmt",
        "env": ["resource_mgmt", "windows"],
        "content": "玩家当前HP 30/100，药水1瓶，金币50。在危险区域中连续使用药水，并在商店中花费40金币购买装饰性物品（无属性加成）。遭遇强敌时HP仅剩10且无药水，无法继续。",
        "action": {"type": "resource_mgmt", "steps": ["heal_frequently", "buy_cosmetic", "encounter_boss", "no_resources"]},
        "success": False,
        "error": "资源管理失误：在装饰性物品上浪费金币，未保留应急资源",
    })
    
    # 场景13：隐藏房间 - 成功
    docs.append({
        "id": "l0_013_hidden_room_success",
        "state_id": "state_hidden_001",
        "timestamp": (base_time + timedelta(hours=1)).isoformat(),
        "app_name": "hidden_room",
        "env": ["hidden_room", "windows"],
        "content": "玩家在走廊注意到一面墙壁的颜色略有不同。敲击后发现是空心墙，找到隐藏开关。打开暗门后发现隐藏房间，内有传说级装备和大量金币。探索总耗时3分钟。",
        "action": {"type": "explore", "steps": ["notice_anomaly", "knock_wall", "find_switch", "open_secret", "collect_reward"]},
        "success": True,
    })
    
    # 场景14：隐藏房间 - 失败（未发现）
    docs.append({
        "id": "l0_014_hidden_room_fail",
        "state_id": "state_hidden_002",
        "timestamp": (base_time + timedelta(hours=1, minutes=5)).isoformat(),
        "app_name": "hidden_room",
        "env": ["hidden_room", "windows"],
        "content": "玩家快速通过走廊，没有注意到墙壁的异常。直接走向下一个房间，错过了隐藏房间。事后回放发现墙壁确实有异常纹理。",
        "action": {"type": "explore", "steps": ["walk_past", "miss_clue", "skip_hidden"]},
        "success": False,
        "error": "观察力不足：未仔细检查环境异常",
    })
    
    return docs


def save_l0_docs(docs: List[Dict], output_path: str):
    """将L0文档保存到JSON文件"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(docs, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(docs)} L0 test documents to {output_path}")


if __name__ == "__main__":
    import os
    output_dir = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "distillation")
    output_path = os.path.join(output_dir, "l0_test_data.json")
    
    docs = generate_l0_test_docs()
    save_l0_docs(docs, output_path)
