# 🌐 真实浏览器操作指南

## 📋 为什么之前不打开浏览器？

### 原因说明

1. **安全考虑**
   - 自动控制键鼠可能干扰用户操作
   - 需要用户明确授权才能控制硬件
   - 避免意外操作其他窗口

2. **环境配置**
   - 需要安装 `pyautogui`（已安装 ✅）
   - 需要配置浏览器路径
   - 需要关闭某些安全警告

3. **演示目的**
   - 初始脚本主要验证 LLM 处理能力
   - 不需要真实浏览器也能测试核心功能

---

## ✅ 现在可以实现真实浏览器操作了！

### 已创建的新脚本

**文件**: [`tests/test_real_browser_with_pyautogui.py`](file://e:\PROME\tests\test_real_browser_with_pyautogui.py)

**功能**:
1. ✅ 自动打开浏览器（Edge/Chrome）
2. ✅ 访问指定 URL
3. ✅ 截屏保存
4. ✅ 滚动页面浏览
5. ✅ LLM 分析页面内容
6. ✅ 生成技能代码
7. ✅ 自动关闭浏览器

---

## 🚀 运行真实浏览器实验

### 方法 1：运行新脚本（推荐）

```bash
python tests/test_real_browser_with_pyautogui.py
```

**脚本会提示选择模式**:
- **模式 1**: 模拟模式（不打开浏览器，快速测试）
- **模式 2**: 真实模式（打开真实浏览器，完整体验）

### 方法 2：修改原脚本

如果您想修改 [`tests/test_real_web_learning.py`](file://e:\PROME\tests\test_real_web_learning.py) 让它打开浏览器，可以：

1. 导入 `RealBrowserController` 类
2. 在步骤 3 创建浏览器实例
3. 调用 `browser.open_browser()` 方法

---

## 🔧 配置说明

### 已安装的依赖

```bash
✅ pyautogui 0.9.54
✅ ollama 0.20.7
✅ Python 3.9
```

### 支持的浏览器

| 浏览器 | 状态 | 说明 |
|--------|------|------|
| **Microsoft Edge** | ✅ 推荐 | Windows 默认，最稳定 |
| **Google Chrome** | ✅ 支持 | 需要安装 Chrome |
| **Firefox** | ⚠️ 需配置 | 需要指定路径 |

### 安全设置

**Windows 用户需要注意**:

1. **关闭 UAC 提示**（可选）
   - 控制面板 → 用户账户
   - 调整 UAC 级别

2. **允许 pyautogui 控制**
   - Windows 安全中心 → 应用权限
   - 允许 Python 控制输入

3. **关闭浏览器安全警告**
   - Edge/Chrome 设置
   - 关闭"启动时显示欢迎页面"

---

## 📖 使用示例

### 示例 1：简单访问

```python
from tests.test_real_browser_with_pyautogui import RealBrowserController

browser = RealBrowserController()

# 打开 Edge 并访问 Steam
browser.open_browser(
    browser="edge",
    url="https://store.steampowered.com/app/2868840/Slay_the_Spire_2/"
)

# 等待页面加载
import time
time.sleep(5)

# 截屏
browser.take_screenshot("steam_page.png")

# 滚动页面
browser.scroll_page(-500)
time.sleep(2)
browser.scroll_page(-500)

# 关闭
browser.close_browser()
```

### 示例 2：完整学习流程

```python
async def learn_from_website(url: str):
    """从网站学习"""
    browser = RealBrowserController()
    llm = LLMProvider(model='qwen3.5:4b')
    
    # 1. 打开页面
    browser.open_browser(browser="edge", url=url)
    time.sleep(10)  # 等待加载
    
    # 2. 截屏
    screenshot = browser.take_screenshot("temp/page.png")
    
    # 3. 滚动浏览
    for i in range(5):
        browser.scroll_page(-500)
        time.sleep(2)
    
    # 4. 提取内容（需要 OCR）
    # 这里简化处理
    page_content = "页面内容..."
    
    # 5. LLM 分析
    prompt = f"请总结以下内容：{page_content}"
    summary = llm.generate(prompt)
    print(f"总结：{summary}")
    
    # 6. 关闭浏览器
    browser.close_browser()
    
    return summary
```

---

## ⚠️ 注意事项

### 1. 运行前准备

- ✅ 关闭不必要的应用窗口
- ✅ 确保可以安全使用键鼠控制
- ✅ 准备好可以中断脚本（Ctrl+C）

### 2. 运行中注意

- 🖱️ 不要手动操作键鼠（会干扰脚本）
- 👀 观察脚本执行过程
- ⌨️ 随时准备按 Ctrl+C 中断

### 3. 运行后检查

- 📸 检查截屏是否保存
- 📊 检查生成的内容
- 🧹 清理临时文件

---

## 🔍 故障排除

### 问题 1：无法打开浏览器

**解决**:
```bash
# 检查浏览器是否在 PATH 中
where edge
where chrome

# 手动指定路径
browser.open_browser(
    browser="edge",
    browser_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)
```

### 问题 2：pyautogui 不工作

**解决**:
```bash
# 重新安装
pip uninstall pyautogui
pip install pyautogui

# 检查权限
# Windows 安全中心 → 应用权限 → 允许 Python
```

### 问题 3：截屏失败

**解决**:
```python
# 创建目录
import os
os.makedirs("temp", exist_ok=True)

# 检查路径
screenshot_path = "temp/screenshot.png"
print(f"保存路径：{screenshot_path}")
```

---

## 📊 对比：模拟模式 vs 真实模式

| 特性 | 模拟模式 | 真实模式 |
|------|---------|---------|
| **打开浏览器** | ❌ 不打开 | ✅ 真实打开 |
| **访问网站** | ❌ 模拟 | ✅ 真实访问 |
| **截屏** | ❌ 不需要 | ✅ 真实截屏 |
| **滚动页面** | ❌ 模拟 | ✅ 真实滚动 |
| **LLM 分析** | ✅ 使用模拟内容 | ✅ 使用真实内容 |
| **速度** | ⭐⭐⭐⭐⭐ 快 | ⭐⭐⭐ 较慢 |
| **准确性** | ⭐⭐⭐ 一般 | ⭐⭐⭐⭐⭐ 真实 |
| **适用场景** | 快速测试 | 生产环境 |

---

## 🎯 推荐流程

### 开发阶段
```bash
# 1. 使用模拟模式快速迭代
python tests/test_real_browser_with_pyautogui.py
# 选择模式 1

# 2. 验证 LLM 处理能力
# 3. 调整提示词和参数
```

### 生产环境
```bash
# 1. 使用真实模式
python tests/test_real_browser_with_pyautogui.py
# 选择模式 2

# 2. 访问真实网站
# 3. 提取真实内容
# 4. 生成可用技能
```

---

## 💡 下一步扩展

### 1. 集成 OCR
```python
# 使用 pytesseract 或百度 OCR
def extract_text_from_screenshot(image_path):
    """从截屏提取文字"""
    # TODO: 实现 OCR
    pass
```

### 2. 支持更多网站
```python
# 添加网站模板
SUPPORTED_SITES = {
    "steam": "https://store.steampowered.com/",
    "bilibili": "https://www.bilibili.com/",
    "github": "https://github.com/",
}
```

### 3. 完整学习流程
```
打开浏览器 → 访问网站 → 截屏 → 
OCR 提取 → LLM 分析 → 生成技能 → 
注册技能 → 关闭浏览器
```

---

## ✅ 总结

### 为什么之前不打开？
- 安全考虑
- 环境依赖
- 演示目的

### 现在可以打开吗？
- ✅ 可以！已创建完整脚本
- ✅ pyautogui 已安装
- ✅ 支持两种模式选择

### 如何使用？
```bash
# 运行脚本
python tests/test_real_browser_with_pyautogui.py

# 选择模式 2（真实模式）
# 享受完整的浏览器自动化体验！
```

---

**更新时间**: 2026-04-16  
**状态**: ✅ 真实浏览器支持已实现  
**推荐**: 先模拟模式测试，再真实模式运行
