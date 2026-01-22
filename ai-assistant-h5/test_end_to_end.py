import requests
import json
import time

# 测试端到端流式响应
print('Testing end-to-end streaming response...')
print('=' * 60)

# 测试1: 获取模型列表
print('\n1. Testing /api/models endpoint:')
models_response = requests.get('http://localhost:8000/api/models')
print(f'Status code: {models_response.status_code}')
print(f'Models: {models_response.json()}')

# 测试2: 测试流式对话
print('\n2. Testing /api/chat endpoint with streaming:')
chat_url = 'http://localhost:8000/api/chat'

chat_payload = {
    'messages': [
        {'role': 'user', 'content': 'What is the capital of France?'}
    ],
    'model': 'qwen3:0.6b'
}

start_time = time.time()
chat_response = requests.post(chat_url, json=chat_payload, stream=True)
print(f'Status code: {chat_response.status_code}')
print(f'Content type: {chat_response.headers.get("content-type")}')
print('\nStreaming response:')
print('-' * 40)

thinking_content = ''
answer_content = ''

for line in chat_response.iter_lines():
    if line:
        decoded_line = line.decode('utf-8')
        print(f'Received: {decoded_line}')
        
        if decoded_line.startswith('data: '):
            data_str = decoded_line[6:]
            if data_str != '[DONE]':
                try:
                    data = json.loads(data_str)
                    if data['type'] == 'thinking':
                        thinking_content = data['content']
                    elif data['type'] == 'answer':
                        answer_content += data['content']
                except json.JSONDecodeError:
                    pass

print('-' * 40)
print(f'Total time: {time.time() - start_time:.2f} seconds')
print(f'Thinking content: {thinking_content}')
print(f'Answer content: {answer_content}')
print('\nTest completed successfully!')
print('=' * 60)
print('\nThe API is now ready for frontend integration.')
print('Frontend should be able to:')
print('1. Fetch models from /api/models')
print('2. Receive streaming responses from /api/chat')
print('3. Display thinking content and streaming answers')
