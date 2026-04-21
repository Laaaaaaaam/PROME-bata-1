import json

# 读取两组数据
with open(r'e:\PROME\tests\exps\reports\exp002_task1_data_20260418_145126.json', 'r', encoding='utf-8') as f:
    data1 = json.load(f)

with open(r'e:\PROME\tests\exps\reports\exp002_task1_data_20260418_151046.json', 'r', encoding='utf-8') as f:
    data2 = json.load(f)

# 合并：取每方案的最佳结果
merged = {}
for scheme in data1 + data2:
    sid = scheme['scheme']
    if sid not in merged or scheme['time_cost'] < merged[sid]['time_cost']:
        merged[sid] = scheme

# 按方案号排序
results = [merged[str(i)] for i in range(6) if str(i) in merged]

with open(r'e:\PROME\tests\exps\reports\exp002_task1_data_merged.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f'合并完成，共 {len(results)} 个方案')
for r in results:
    print(f"  方案 {r['scheme']}: {r['scheme_name']} - {r['time_cost']:.2f}s ({len(r['steps'])}次调用)")
