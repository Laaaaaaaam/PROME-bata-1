"""测试火山引擎 API 格式"""
import urllib.request
import urllib.error
import json

API_KEY = "ark-80147062-c8b7-4fb1-b0a2-759553b49ffd-1e3b4"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
MODEL = "deepseek-v3-2-251201"

# 测试不同的 API 格式
test_configs = [
    {
        'name': 'OpenAI 格式 (messages)',
        'data': {
            'model': MODEL,
            'messages': [{'role': 'user', 'content': 'Hello'}],
        }
    },
    {
        'name': 'Completion 格式 (prompt)',
        'data': {
            'model': MODEL,
            'prompt': 'Hello',
        }
    },
    {
        'name': '输入格式 (input)',
        'data': {
            'model': MODEL,
            'input': 'Hello',
        }
    },
    {
        'name': '查询格式 (query)',
        'data': {
            'model': MODEL,
            'query': 'Hello',
        }
    },
    {
        'name': '文本格式 (text)',
        'data': {
            'model': MODEL,
            'text': 'Hello',
        }
    },
]

headers = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}

for config in test_configs:
    print(f"\n测试：{config['name']}")
    print("-" * 60)
    
    try:
        request_data = json.dumps(config['data']).encode('utf-8')
        req = urllib.request.Request(
            API_URL,
            data=request_data,
            headers=headers,
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"✅ 成功!")
            print(f"响应：{json.dumps(result, ensure_ascii=False, indent=2)[:500]}")
            break
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else ''
        print(f"❌ HTTP {e.code}: {error_body[:200]}")
    except Exception as e:
        print(f"❌ 错误：{e}")

print("\n\n如果以上都失败，尝试检查 API 文档或使用正确的端点")
