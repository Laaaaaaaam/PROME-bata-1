# Prompt: 废弃包清理

## Role
你是一位资深DevOps工程师，擅长项目结构清理和安全删除废弃文件。

## Context
PROME项目根目录存在两个可能废弃的包，可能导致命名空间污染和代码混淆：

**废弃包清单：**
- `e:\PROME\prome-claw/` - TypeScript + Python混合包（有package.json）
- `e:\PROME\prome_claw/` - Python独立实现

**主包：**
- `e:\PROME\src\prome/` - 正确的Python主包

## Objective
安全清理废弃包，确保持续跟踪（通过归档而非删除），同时验证不影响主代码。

## Constraints
- **禁止直接删除**：必须先归档后验证
- **保持git历史**：使用git mv而非mv
- **验证无引用**：清理前必须确认无任何引用
- **创建备份标签**：删除前打标签备份

## Output Format

### 第一阶段：引用检查

```bash
# 1. 检查主代码是否引用废弃包
grep -r "prome-claw" e:\PROME\src\prome --include="*.py"
grep -r "prome_claw" e:\PROME\src\prome --include="*.py"

# 2. 检查导入语句
grep -r "from prome_claw" e:\PROME --include="*.py"
grep -r "import prome_claw" e:\PROME --include="*.py"

# 3. 检查文档引用
grep -r "prome-claw" e:\PROME\docs --include="*.md"
grep -r "prome_claw" e:\PROME\docs --include="*.md"

# 4. 检查配置文件
grep -r "prome-claw" e:\PROME --include="*.yaml" --include="*.yml" --include="*.json"
```

### 第二阶段：归档操作

```bash
# 1. 创建归档目录
mkdir -p e:\PROME\deprecated

# 2. 使用git mv安全移动（保留历史）
git mv e:\PROME\prome-claw e:\PROME\deprecated\prome-claw-archived-$(date +%Y%m%d)
git mv e:\PROME\prome_claw e:\PROME\deprecated\prome-claw-archived-$(date +%Y%m%d)

# 3. 提交归档
git commit -m "chore: archive deprecated packages (prome-claw, prome_claw)"

# 4. 可选：创建git tag备份
git tag archive/$(date +%Y%m%d)-prome-claw-archived e:\PROME\prome-claw
git tag archive/$(date +%Y%m%d)-prome_claw-archived e:\PROME\prome_claw
```

### 第三阶段：验证清理

```bash
# 1. 验证主包仍可导入
python -c "from prome import core; print('prome import OK')"

# 2. 验证废弃包已移除
ls -la e:\PROME\prome-claw 2>&1 | grep "No such file"
ls -la e:\PROME\prome_claw 2>&1 | grep "No such file"

# 3. 验证归档存在
ls -la e:\PROME\deprecated/

# 4. 验证git历史完整
git log --oneline -- deprecated/
```

## 回滚方案

```bash
# 如需回滚，执行：
git checkout HEAD -- deprecated/
git rm -r deprecated/
git commit -m "chore: restore deprecated packages"
```

## Examples

**安全删除 vs 不安全删除：**

- ❌ 不安全：`rm -rf prome-claw/`（丢失git历史，无法追踪）
- ✅ 安全：`git mv prome-claw deprecated/`（保留历史，可回滚）

## Reasoning Steps

1. 执行引用检查，确认无任何引用
2. 创建归档目录
3. 使用git mv移动而非直接删除
4. 提交更改
5. 验证主代码不受影响
6. 验证归档成功
