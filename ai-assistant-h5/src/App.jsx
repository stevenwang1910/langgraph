import React, { useState, useEffect, useRef } from 'react';
import './App.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [thinking, setThinking] = useState('');
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('qwen3:0.6b');
  const [showThinking, setShowThinking] = useState(true);
  const messagesEndRef = useRef(null);

  // 获取可用模型
  useEffect(() => {
    fetch('http://localhost:8000/api/models')
      .then(response => response.json())
      .then(data => {
        setModels(data.models);
        // 如果qwen3:0.6b不在列表中，使用第一个模型
        if (data.models.length > 0 && !data.models.includes('qwen3:0.6b')) {
          setSelectedModel(data.models[0]);
        }
      })
      .catch(error => console.error('Error fetching models:', error));
  }, []);

  // 滚动到最新消息
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, thinking]);

  // 发送消息
  const handleSend = async () => {
    if (!input.trim() || isStreaming) return;

    const newMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, newMessage]);
    setInput('');
    setIsStreaming(true);
    setThinking('');

    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          messages: [{ role: 'user', content: input }],
          model: selectedModel
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let assistantMessage = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6).trim();
            if (dataStr === '[DONE]') break;
            if (!dataStr) continue;
            
            try {
              const data = JSON.parse(dataStr);
              
              console.log('Received data:', data);
              
              if (data.type === 'thinking') {
                setThinking(data.content);
                console.log('Thinking:', data.content);
              } else if (data.type === 'answer') {
                assistantMessage += data.content;
                console.log('Answer chunk:', data.content);
                console.log('Full answer so far:', assistantMessage);
                
                // 更新消息列表
                setMessages(prevMessages => {
                  const existingAssistantIndex = prevMessages.findIndex(
                    msg => msg.role === 'assistant' && msg.isStreaming
                  );
                  
                  if (existingAssistantIndex >= 0) {
                    const updated = [...prevMessages];
                    updated[existingAssistantIndex] = {
                      role: 'assistant',
                      content: assistantMessage,
                      isStreaming: true
                    };
                    console.log('Updating existing assistant message');
                    return updated;
                  } else {
                    console.log('Adding new assistant message');
                    return [...prevMessages, {
                      role: 'assistant',
                      content: assistantMessage,
                      isStreaming: true
                    }];
                  }
                });
              } else if (data.type === 'end') {
                console.log('Streaming ended');
                // 流式结束，更新助手消息状态
                setMessages(prevMessages => {
                  const existingAssistantIndex = prevMessages.findIndex(
                    msg => msg.role === 'assistant' && msg.isStreaming
                  );
                  
                  if (existingAssistantIndex >= 0) {
                    const updated = [...prevMessages];
                    updated[existingAssistantIndex] = {
                      role: 'assistant',
                      content: assistantMessage,
                      isStreaming: false
                    };
                    return updated;
                  }
                  return prevMessages;
                });
                setIsStreaming(false);
                setThinking('');
              }
            } catch (error) {
              console.error('Error parsing SSE data:', error);
              console.error('Raw data:', dataStr);
            }
          }
        }
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setIsStreaming(false);
      setThinking('');
      // 添加错误消息
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, there was an error processing your request. Please try again.',
        isStreaming: false
      }]);
    }
  };

  // 处理键盘回车
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="app">
      <div className="header">
        <h1>AI Assistant</h1>
        <div className="model-selector">
          <label htmlFor="model">Model:</label>
          <select
            id="model"
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            disabled={isStreaming}
          >
            {models.map(model => (
              <option key={model} value={model}>{model}</option>
            ))}
          </select>
          <button 
            className="toggle-thinking"
            onClick={() => setShowThinking(!showThinking)}
            disabled={isStreaming}
          >
            {showThinking ? 'Hide Thinking' : 'Show Thinking'}
          </button>
        </div>
      </div>
      
      <div className="messages">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.role}`}>
            <div className="message-header">
              <span className="role">{msg.role === 'user' ? 'You' : 'AI'}</span>
              {msg.role === 'assistant' && msg.isStreaming && (
                <span className="loading">Loading...</span>
              )}
            </div>
            <div className="message-content">{msg.content}</div>
          </div>
        ))}
        
        {isStreaming && showThinking && thinking && (
          <div className="message assistant thinking">
            <div className="message-header">
              <span className="role">AI (Thinking)</span>
            </div>
            <div className="message-content">{thinking}</div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      <div className="input-area">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Type your message here..."
          disabled={isStreaming}
          rows={3}
        />
        <button
          onClick={handleSend}
          disabled={isStreaming || !input.trim()}
        >
          {isStreaming ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
}

export default App;