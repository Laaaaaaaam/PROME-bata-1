#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""提取并清理实验输出的实际内容"""
import json
import re

def clean_ansi(text):
    # 移除 ANSI 转义序列
    ansi_escape = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
    return ansi_escape.sub('', text)

def extract_key_content(text, max_len=3000):
    """提取关键内容，移除开头的 Thinking... 过程"""
    cleaned = clean_ansi(text)
    # 尝试找到实际输出部分
    # 跳过 thinking 过程
    markers = ['...done thinking.', '】\n', '【最终方案】', '# ']
    for marker in markers:
        idx = cleaned.find(marker)
        if idx != -1:
            cleaned = cleaned[idx + len(marker):]
            break
    
    cleaned = cleaned.strip()
    if len(cleaned) > max_len:
        return cleaned[:max_len] + '\n\n... [内容已截断，总长度: {} 字符]'.format(len(cleaned))
    return cleaned

# 读取实验数据
with open(r'e:\PROME\tests\exps\reports\exp002_task1_data_20260418_123415.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

output = []

for scheme in data:
    scheme_num = scheme['scheme']
    scheme_name = scheme['scheme_name']
    
    output.append('\n' + '='*80)
    output.append('方案 {}: {}'.format(scheme_num, scheme_name))
    output.append('='*80)
    
    if scheme_num == '0':
        # 方案 0: 直接输出
        content = extract_key_content(scheme['content'], 4000)
        output.append('\n【实际输出内容】:\n')
        output.append(content)
        
    elif scheme_num == '1':
        # 方案 1: 生成 + 自仲裁
        gen_content = extract_key_content(scheme['generated_content'], 3000)
        arb_content = extract_key_content(scheme['arbitration_result'], 2000)
        
        output.append('\n【A 生成内容】:\n')
        output.append(gen_content)
        output.append('\n' + '-'*60)
        output.append('\n【A 自仲裁结果】:\n')
        output.append(arb_content)
        
    elif scheme_num == '2':
        # 方案 2: A→B→C→D 深度协作
        gen_content = extract_key_content(scheme['generated_content'], 2000)
        theo_content = extract_key_content(scheme['theoretical_critique'], 2000)
        prac_content = extract_key_content(scheme['practical_critique'], 2000)
        arb_content = extract_key_content(scheme['arbitration_result'], 2500)
        
        output.append('\n【A 生成内容】:\n')
        output.append(gen_content)
        output.append('\n' + '-'*60)
        output.append('\n【B 理论批判】:\n')
        output.append(theo_content)
        output.append('\n' + '-'*60)
        output.append('\n【C 现实批判】:\n')
        output.append(prac_content)
        output.append('\n' + '-'*60)
        output.append('\n【D 仲裁结果】:\n')
        output.append(arb_content)
    
    output.append('\n')

# 写入文件
with open(r'e:\PROME\tests\exps\reports\exp002_actual_outputs.md', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print('输出内容已提取至: exp002_actual_outputs.md')
print('方案数量:', len(data))
for scheme in data:
    print('  - 方案 {}: {} ({:.2f}s)'.format(scheme['scheme'], scheme['scheme_name'], scheme['time_cost']))
