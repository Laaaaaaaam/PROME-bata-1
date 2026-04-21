"""
EXP_001 Phase 1 简单验证
直接读取文件验证修改是否正确
"""
import sys

print("="*60)
print("EXP_001 Phase 1 代码修改验证")
print("="*60)

# 验证 T001: 白名单脱敏
print("\n=== T001: 白名单脱敏验证 ===")
event_bus_file = r"e:\PROME\src\prome\core\event_bus.py"
with open(event_bus_file, 'r', encoding='utf-8') as f:
    content = f.read()

checks = [
    ("_PUBLIC_FIELDS 常量", "_PUBLIC_FIELDS = {" in content),
    ("白名单脱敏逻辑", "k.lower() in _PUBLIC_FIELDS" in content),
    ("安全默认注释", "安全默认" in content or "白名单" in content),
    ("白名单包含 user_answer", '"user_answer"' in content),
    ("白名单包含 msg", '"msg"' in content),
    ("白名单包含 timestamp", '"timestamp"' in content),
]

all_passed = True
for check_name, result in checks:
    status = "✅" if result else "❌"
    print(f"{status} {check_name}: {'通过' if result else '失败'}")
    if not result:
        all_passed = False

# 验证 T002: 优先级语义
print("\n=== T002: 优先级语义验证 ===")
test_file = r"e:\PROME\tests\exps\exp_001_group_a.py"
with open(test_file, 'r', encoding='utf-8') as f:
    test_content = f.read()

test_checks = [
    ("升序注释", "升序" in test_content),
    ("低优先级先执行", '["low", "high"]' in test_content),
    ("priority=1 先执行", "priority=1 先于 priority=10" in test_content),
]

for check_name, result in test_checks:
    status = "✅" if result else "❌"
    print(f"{status} {check_name}: {'通过' if result else '失败'}")
    if not result:
        all_passed = False

print("\n" + "="*60)
if all_passed:
    print("Phase 1 所有代码修改验证通过 ✅")
    print("\n修改总结:")
    print("1. event_bus.py: 实现白名单脱敏机制")
    print("2. exp_001_group_a.py: 更新优先级语义为升序")
    print("\n预期效果:")
    print("- 脱敏安全性：从部分脱敏升级为白名单机制")
    print("- 测试通过率：实验组 A 从 94.4% 提升至 100%")
else:
    print("Phase 1 代码修改验证失败 ❌")
    print("请检查修改是否正确应用")
print("="*60)

sys.exit(0 if all_passed else 1)
