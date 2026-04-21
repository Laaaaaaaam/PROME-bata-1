"""测试火山引擎可用模型"""
import urllib.request
import urllib.error
import json

API_KEY = "ark-80147062-c8b7-4fb1-b0a2-759553b49ffd-1e3b4"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"

# 测试可能的模型名称
test_models = [
    "glm-flash",
    "glm-4-flash", 
    "glm-4-air",
    "glm-4",
    "glm-3-pro",
    "deepseek-v3-2-251201",
    "doubao-pro-4k",
    "doubao-lite-4k"
]

headers = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}

print("测试火山引擎可用模型...")
print("=" * 60)

for model in test_models:
    print(f"\n测试模型：{model}")
    
    try:
        data = {
            'model': model,
            'input': 'Hello',
            'max_output_tokens': 5
        }
        
        request_data = json.dumps(data).encode('utf-8')
        req = urllib.request.Request(
            API_URL,
            data=request_data,
            headers=headers,
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            if 'output' in result:
                print(f"  ✅ {model} 可用")
                break
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else ''
        if 'NotFound' in error_body:
            print(f"  ❌ {model} 不存在")
        else:
            print(f"  ⚠️  {model} 错误：{e.code}")
    except Exception as e:
        print(f"  ❌ {model} 异常：{e}")

print("\n" + "=" * 60)
print("测试完成")
