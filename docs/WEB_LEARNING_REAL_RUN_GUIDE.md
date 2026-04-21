# PROME 网页学习实际运行指南

## 一、环境准备

### 1.1 系统要求

| 要求 | 说明 |
|------|------|
| 操作系统 | Windows 10/11（带GUI） |
| Python | 3.9+ |
| 内存 | ≥8GB |
| 显示器 | 必须（GUI自动化需要） |
| 网络 | 稳定的互联网连接 |

### 1.2 依赖安装

```bash
# 1. 安装PROME
pip install -e .

# 2. 安装GUI自动化依赖
pip install pyautogui pillow

# 3. 安装浏览器（如果未安装）
# Windows: 下载Chrome安装包
# 或使用系统自带Edge浏览器
```

### 1.3 环境变量配置

创建 `.env` 文件：

```env
# LLM配置（必须）
LLM_API_KEY=your_zhipu_api_key
LLM_MODEL=glm-4-flash
LLM_VISION_MODEL=glm-4v-flash

# 数据路径
CHROMA_PERSIST_DIRECTORY=data/chroma_db
LOG_LEVEL=INFO

# 浏览器配置
BROWSER_TYPE=chrome  # 或 edge, firefox
```

---

## 二、实际运行方案

### 方案A：本地GUI环境运行（推荐）

#### 2.1 准备工作

```bash
# 1. 确保有显示器连接
# 2. 关闭屏幕保护程序
# 3. 关闭自动锁屏
# 4. 确保浏览器已安装
```

#### 2.2 运行命令

```bash
# 使用完整测试脚本
python scripts/run_web_learning_real.py
```

#### 2.3 预期行为

```
1. 程序启动，初始化六大模块
2. 自动打开浏览器
3. 自动导航到百度
4. 自动输入"杀戮尖塔2 教程 攻略"
5. 自动点击搜索
6. 自动浏览搜索结果
7. 自动点击教程链接
8. OCR识别教程内容
9. LLM提取操作步骤
10. 生成技能代码
11. 触发知识蒸馏
12. 存储到记忆系统
```

---

### 方案B：远程桌面/VNC运行

#### 2.1 配置远程桌面

```bash
# Windows远程桌面
# 1. 启用远程桌面
# 2. 配置防火墙规则
# 3. 使用mstsc连接

# 或使用VNC
# 1. 安装TightVNC或RealVNC
# 2. 配置VNC服务器
# 3. 使用VNC客户端连接
```

#### 2.2 运行方式

```bash
# 通过远程桌面连接后，在远程会话中运行
python scripts/run_web_learning_real.py
```

---

### 方案C：虚拟机运行

#### 2.1 虚拟机配置

```bash
# VirtualBox/VMware配置
# 1. 分配至少4GB内存
# 2. 启用3D加速
# 3. 配置网络为NAT或桥接
# 4. 安装Guest Additions/VMware Tools
```

#### 2.2 运行方式

```bash
# 在虚拟机GUI中运行
python scripts/run_web_learning_real.py
```

---

## 三、实际运行脚本

创建文件 `scripts/run_web_learning_real.py`：

```python
"""
PROME 网页学习实际运行脚本
在GUI环境中自动执行浏览器操作
"""
import asyncio
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """实际运行：自动浏览网页学习游戏教程"""
    
    print("=" * 70)
    print("PROME 网页学习 - 实际运行模式")
    print("=" * 70)
    print()
    print("⚠️  注意事项:")
    print("  1. 运行期间请勿操作鼠标和键盘")
    print("  2. 确保浏览器已安装")
    print("  3. 确保网络连接正常")
    print("  4. 移动鼠标到左上角可紧急停止")
    print()
    print("-" * 70)
    print()
    
    from prome.meta.controller import MetaController, MetaConfig
    from prome.tasks.web_learning_task import create_web_learning_task
    from prome.skills.primitives.web_skills import register_web_skills
    from prome.loops.orchestrator import ThreeLoopOrchestrator
    from prome.core.schemas import State
    
    # 启用安全模式
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.3
    
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=5.0,
        llm_timeout=60.0
    )
    
    ctrl = MetaController(cfg)
    
    try:
        print("[1/6] 初始化系统...")
        await ctrl.start()
        register_web_skills(ctrl.skill_registry)
        print("      ✓ 系统初始化完成")
        print()
        
        print("[2/6] 创建学习任务...")
        task = create_web_learning_task(
            game_name="杀戮尖塔2",
            tutorial_keywords=["教程", "攻略", "指南", "新手"],
            max_pages=3,
            target_skills=2
        )
        print(f"      任务: {task.to_goal_string()[:60]}...")
        print()
        
        print("[3/6] 初始化三层循环...")
        orchestrator = ThreeLoopOrchestrator(
            memory_manager=ctrl.memory_manager,
            skill_registry=ctrl.skill_registry,
            llm_provider=ctrl._llm_provider,
            vector_db=ctrl.chroma,
            max_loop_cycles=5,
            inner_max_iterations=10,
            outer_success_threshold=0.6
        )
        print("      ✓ 三层循环初始化完成")
        print()
        
        print("[4/6] 开始执行任务...")
        print("      >>> 请勿操作鼠标和键盘 <<<")
        print()
        
        initial_state = State(
            state_id="initial",
            features={
                "task_type": "web_learning",
                "game_name": "杀戮尖塔2"
            },
            raw_context=str(task.get_initial_context())
        )
        
        result = orchestrator.run_task(
            initial_state=initial_state,
            goal=task.to_goal_string(),
            task_type="web_learning"
        )
        
        print()
        print("-" * 70)
        print()
        
        print("[5/6] 任务结果:")
        print()
        print(f"  成功: {'✓' if result.get('success') else '✗'}")
        print(f"  循环次数: {result.get('cycles', 0)}")
        print(f"  学习技能: {result.get('skills_learned', [])}")
        print()
        
        print("[6/6] 查看提炼的知识...")
        print()
        
        stats = ctrl.get_stats()
        print(f"  探索状态数: {stats.get('exploration_count', 0)}")
        
        if ctrl._distillation_engine:
            dist_stats = ctrl._distillation_engine.get_stats()
            print(f"  L0→L1 蒸馏: {dist_stats.get('l0_l1_calls', 0)} 次")
            print(f"  L1→L2 蒸馏: {dist_stats.get('l1_l2_calls', 0)} 次")
            print(f"  L2→L3 蒸馏: {dist_stats.get('l2_l3_calls', 0)} 次")
        
        print()
        print("=" * 70)
        print("任务完成！")
        print("=" * 70)
        
    except Exception as e:
        logger.error(f"任务失败: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
    
    finally:
        print()
        print("正在停止系统...")
        await ctrl.stop()
        print("✓ 系统已停止")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 四、运行步骤

### 4.1 步骤一：环境检查

```bash
# 检查Python版本
python --version  # 应该是 3.9+

# 检查依赖
python -c "import pyautogui; print('pyautogui OK')"
python -c "import paddleocr; print('paddleocr OK')"
python -c "from prome.meta.controller import MetaController; print('PROME OK')"

# 检查环境变量
python -c "import os; print(os.getenv('LLM_API_KEY', 'NOT SET'))"
```

### 4.2 步骤二：准备数据目录

```bash
# 创建数据目录
mkdir data\chroma_db
mkdir logs

# 清理旧数据（可选）
del data\world_state.db
```

### 4.3 步骤三：运行程序

```bash
# 运行实际学习脚本
python scripts/run_web_learning_real.py
```

---

## 五、预期输出示例

```
======================================================================
PROME 网页学习 - 实际运行模式
======================================================================

⚠️  注意事项:
  1. 运行期间请勿操作鼠标和键盘
  2. 确保浏览器已安装
  3. 确保网络连接正常
  4. 移动鼠标到左上角可紧急停止

----------------------------------------------------------------------

[1/6] 初始化系统...
      ✓ 系统初始化完成

[2/6] 创建学习任务...
      任务: 在浏览器中搜索并学习 杀戮尖塔2 的游戏教程...

[3/6] 初始化三层循环...
      ✓ 三层循环初始化完成

[4/6] 开始执行任务...
      >>> 请勿操作鼠标和键盘 <<<
      
      [浏览器自动打开]
      [自动导航到百度]
      [自动输入搜索词]
      [自动点击搜索]
      [OCR识别搜索结果]
      [自动点击教程链接]
      [OCR识别教程内容]
      [LLM提取操作步骤]
      [生成技能代码]

----------------------------------------------------------------------

[5/6] 任务结果:

  成功: ✓
  循环次数: 3
  学习技能: ['search_tutorial', 'extract_guide', 'click_link']

[6/6] 查看提炼的知识...

  探索状态数: 25
  L0→L1 蒸馏: 1 次
  L1→L2 蒸馏: 1 次
  L2→L3 蒸馏: 1 次

======================================================================
任务完成！
======================================================================
```

---

## 六、故障排除

### 6.1 常见问题

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 鼠标不移动 | pyautogui权限问题 | 以管理员身份运行 |
| OCR识别失败 | PaddleOCR模型未下载 | 等待模型下载完成 |
| LLM调用超时 | 网络问题 | 检查网络连接 |
| 浏览器未打开 | 浏览器路径错误 | 配置BROWSER_PATH |
| 找不到元素 | 屏幕分辨率不匹配 | 调整分辨率到1920x1080 |

### 6.2 调试模式

```bash
# 启用详细日志
set LOG_LEVEL=DEBUG
python scripts/run_web_learning_real.py
```

### 6.3 安全模式

程序已内置安全机制：
- `pyautogui.FAILSAFE = True` - 移动鼠标到左上角可中止程序
- `pyautogui.PAUSE = 0.3` - 每个动作后暂停0.3秒

---

## 七、验证学习效果

### 7.1 查看注册的技能

```bash
python -c "from prome.skills.registry import SkillRegistryImpl; r = SkillRegistryImpl(); print(r.list_skills())"
```

### 7.2 查看提炼的知识

```bash
python scripts/show_knowledge.py
```

### 7.3 持续学习其他游戏

修改脚本中的 `game_name` 参数：

```python
task = create_web_learning_task(
    game_name="原神",  # 修改游戏名称
    tutorial_keywords=["教程", "攻略", "指南"],
    max_pages=3,
    target_skills=2
)
```

---

## 八、六大模块实际运行行为

| 模块 | 实际运行时的行为 |
|------|-----------------|
| **感知管道** | 实时截屏、YOLO检测按钮、OCR识别网页文字 |
| **三脑架构** | Archivist记录每次点击、Planner选择最优链接、Actor执行点击 |
| **世界状态图** | 存储每个网页状态、记录页面跳转关系、Simhash去重 |
| **记忆系统** | 向量存储教程内容、检索相似案例 |
| **三层循环** | Inner执行浏览、Middle分析失败、Outer学习技能 |
| **四级蒸馏** | L0日志→L1房间知识→L2会话知识→L3跨游戏原则 |

---

## 九、注意事项

1. **运行前**：关闭其他可能干扰的程序
2. **运行中**：不要操作鼠标键盘
3. **紧急停止**：快速移动鼠标到屏幕左上角
4. **网络**：确保网络稳定，LLM API可访问
5. **时间**：完整运行可能需要5-10分钟
