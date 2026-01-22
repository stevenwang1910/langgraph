import requests
import json

# 测试流式对话端点
url = 'http://localhost:8000/api/chat'

# 测试数据
payload = {
    'messages': [
        {'role': 'user', 'content': 'Hello, how are you?'}
    ],
    'model': 'qwen3:0.6b'
}

# 发送请求并处理流式响应
response = requests.post(url, json=payload, stream=True)

print('Testing streaming response from /api/chat...')
print(f'Response status code: {response.status_code}')
print(f'Response headers: {dict(response.headers)}')
print('\nStreaming data:')
print('-' * 50)

# 处理流式数据
for line in response.iter_lines():
    if line:
        # 解码并打印数据
        decoded_line = line.decode('utf-8')
        print(f'Received: {decoded_line}')

print('-' * 50)
print('Streaming test completed.')
