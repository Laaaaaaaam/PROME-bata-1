# PROME 网页学习实际运行方案

## 一、方案概述

本方案用于在真实GUI环境中运行PROME系统，实现自主浏览网页学习游戏教程的功能。

### 六大模块实际运行行为

| 模块 | 实际行为 | 输出 |
|------|----------|------|
| **感知管道** | 截屏→YOLO检测按钮→OCR识别文字 | 网页内容文本 |
| **三脑架构** | Archivist记录状态→Planner选择动作→Actor执行点击 | 浏览动作序列 |
| **世界状态图** | SQLite存储网页状态→记录页面跳转关系 | 状态图数据库 |
| **记忆系统** | ContextRAM短期记忆→ChromaDB向量存储 | 教程知识库 |
| **三层循环** | Inner执行浏览→Middle分析失败→Outer学习技能 | 学习结果 |
| **四级蒸馏** | L0日志→L1房间知识→L2会话知识→L3原则 | 提炼的知识 |

---

## 二、环境准备

### 2.1 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows 10/11（必须有GUI） |
| Python | 3.9+ |
| 内存 | ≥8GB |
| 显示器 | 必须连接（GUI自动化需要） |
| 网络 | 稳定的互联网连接 |
| 浏览器 | Chrome 或 Edge |

### 2.2 依赖安装

```powershell
# 1. 进入项目目录
cd e:\PROME

# 2. 安装PROME
pip install -e .

# 3. 安装GUI自动化依赖
pip install pyautogui pillow

# 4. 安装OCR（如果未安装）
pip install paddleocr paddlepaddle
```

### 2.3 环境变量配置

创建 `.env` 文件在项目根目录：

```env
# LLM配置（必须）
LLM_API_KEY=your_zhipu_api_key_here
LLM_MODEL=glm-4-flash
LLM_VISION_MODEL=glm-4v-flash

# 数据路径
CHROMA_PERSIST_DIRECTORY=data/chroma_db
LOG_LEVEL=INFO

# 浏览器配置（可选）
BROWSER_TYPE=chrome
```

---

## 三、运行步骤

### 步骤1：环境检查

```powershell
# 检查Python版本
python --version

# 检查依赖
python -c "import pyautogui; print('pyautogui OK')"
python -c "import paddleocr; print('paddleocr OK')"
python -c "from prome.meta.controller import MetaController; print('PROME OK')"

# 检查API Key
python -c "import os; print('API Key:', 'SET' if os.getenv('LLM_API_KEY') else 'NOT SET')"
```

### 步骤2：准备数据目录

```powershell
# 创建数据目录
mkdir data\chroma_db -Force
mkdir logs -Force

# 清理旧数据（可选，全新开始）
Remove-Item data\world_state.db -Force -ErrorAction SilentlyContinue
Remove-Item data\chroma_db\* -Recurse -Force -ErrorAction SilentlyContinue
```

### 步骤3：运行程序

```powershell
# 运行实际学习脚本
python scripts\run_web_learning_real.py
```

### 步骤4：观察运行

程序启动后会显示：
```
======================================================================
PROME 网页学习 - 实际运行模式
======================================================================

⚠️  重要提示:
  1. 运行期间请勿操作鼠标和键盘
  2. 确保浏览器已安装（Chrome或Edge）
  3. 确保网络连接正常
  4. 移动鼠标到左上角可紧急停止
  5. 预计运行时间: 3-10分钟

按 Enter 键开始运行...
```

按Enter后，系统将：
1. 自动打开浏览器
2. 导航到搜索引擎
3. 输入搜索词
4. 点击搜索结果
5. 浏览教程页面
6. 提取知识

---

## 四、预期输出

### 4.1 控制台输出

```
[环境检查]
  ✓ pyautogui 已安装
  ✓ paddleocr 已安装
  ✓ PROME 模块可用
  ✓ LLM API Key 已配置

✓ 环境检查通过

======================================================================
PROME 网页学习 - 实际运行模式
======================================================================

[1/6] 初始化系统...
      ✓ 系统初始化完成

[2/6] 创建学习任务...
      目标: 在浏览器中搜索并学习 杀戮尖塔2 的游戏教程...

[3/6] 初始化三层循环...
      ✓ 三层循环初始化完成

[4/6] 开始执行任务...
      >>> 请勿操作鼠标和键盘 <<<
      >>> 移动鼠标到左上角可紧急停止 <<<

      [浏览器自动打开]
      [自动导航到百度]
      [自动输入搜索词]
      [OCR识别搜索结果]
      [自动点击教程链接]
      [OCR识别教程内容]
      [LLM提取操作步骤]

----------------------------------------------------------------------

[5/6] 任务结果:

  状态: ✓ 成功
  循环次数: 3
  学习技能: ['search_tutorial', 'extract_guide']
  遇到错误: 0

[6/6] 查看提炼的知识...

  探索状态数: 25
  L0→L1 蒸馏: 1 次
  L1→L2 蒸馏: 1 次
  L2→L3 蒸馏: 1 次

======================================================================
✓ 任务完成！知识已通过四级蒸馏系统提炼
======================================================================
```

### 4.2 生成的知识

**L0 日志**（存储在SQLite）：
```
[2024-01-15 10:30:01] 打开浏览器
[2024-01-15 10:30:05] 导航到 www.baidu.com
[2024-01-15 10:30:08] 输入搜索词: 杀戮尖塔2 教程
[2024-01-15 10:30:10] 点击搜索按钮
[2024-01-15 10:30:12] OCR识别搜索结果
...
```

**L1 知识**（网站结构）：
```
百度搜索页面结构：
- 搜索框位于页面中央
- 搜索按钮在搜索框右侧
- 搜索结果为列表形式
- 每个结果包含标题、摘要、URL
```

**L2 知识**（本次学习总结）：
```
杀戮尖塔2教程学习总结：
1. 找到了3个相关教程网站
2. 提取了基础操作指南
3. 识别了卡牌系统介绍
4. 学习了遗物获取方法
```

**L3 知识**（通用策略）：
```
游戏教程搜索通用策略：
1. 使用"游戏名+教程/攻略/指南"作为关键词
2. 优先选择官方或权威网站的教程
3. 注意教程的更新时间
4. 结合多个来源交叉验证
```

---

## 五、验证学习效果

### 5.1 查看世界状态图

```powershell
python scripts\show_knowledge.py
```

### 5.2 查看数据库内容

```powershell
# 查看SQLite状态
sqlite3 data\world_state.db "SELECT COUNT(*) FROM states;"

# 查看ChromaDB集合
python -c "from prome.memory.chroma_vector_db import ChromaVectorDB; db = ChromaVectorDB(); print(db.list_collections())"
```

### 5.3 查看注册的技能

```powershell
python -c "from prome.skills.registry import SkillRegistryImpl; r = SkillRegistryImpl(); print(r.list_skills())"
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
| API Key错误 | 环境变量未设置 | 检查.env文件 |

### 6.2 调试模式

```powershell
# 启用详细日志
$env:LOG_LEVEL="DEBUG"
python scripts\run_web_learning_real.py
```

### 6.3 安全机制

程序内置安全机制：
- `pyautogui.FAILSAFE = True` - 移动鼠标到左上角可中止程序
- `pyautogui.PAUSE = 0.5` - 每个动作后暂停0.5秒

---

## 七、扩展使用

### 7.1 学习其他游戏

修改脚本中的参数：

```python
task = create_web_learning_task(
    game_name="原神",  # 修改游戏名称
    tutorial_keywords=["教程", "攻略", "新手入门"],
    max_pages=5,
    target_skills=3
)
```

### 7.2 自定义搜索关键词

```python
task = create_web_learning_task(
    game_name="艾尔登法环",
    tutorial_keywords=["BOSS攻略", "武器推荐", "流派build"],
    max_pages=3,
    target_skills=2
)
```

---

## 八、注意事项

1. **运行前**
   - 关闭屏幕保护程序
   - 关闭自动锁屏
   - 关闭可能干扰的程序
   - 确保浏览器已安装

2. **运行中**
   - 不要操作鼠标键盘
   - 保持网络稳定
   - 观察控制台输出

3. **紧急停止**
   - 快速移动鼠标到屏幕左上角

4. **运行时间**
   - 完整运行需要3-10分钟
   - 取决于网络速度和LLM响应

---

## 九、运行方案对比

| 方案 | 适用场景 | 优点 | 缺点 |
|------|----------|------|------|
| **本地GUI运行** | 有显示器的开发机 | 最简单直接 | 需要物理显示器 |
| **远程桌面** | 远程服务器 | 可远程操作 | 需要配置RDP |
| **虚拟机** | 隔离测试环境 | 安全隔离 | 性能有损耗 |

推荐使用**本地GUI运行**方案进行首次测试。
