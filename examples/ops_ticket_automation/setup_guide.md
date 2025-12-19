# 运维工单自动创建系统 - 设置指南

## 1. 环境准备

### 1.1 安装 Ollama
请确保您的系统已经安装了 Ollama：
- 访问 https://ollama.com/ 下载并安装 Ollama
- 安装完成后，确保 Ollama 服务正在运行

### 1.2 拉取所需模型
运行以下命令拉取 qwen 模型：
```bash
ollama pull qwen
```

如果您确实需要使用 qwen3.0:06.b 模型，请运行：
```bash
ollama pull qwen3.0:06.b
```

### 1.3 安装 Python 依赖
```bash
pip install -U langgraph langchain-ollama langchain-mcp-adapters
```

如果您遇到安装问题，可以尝试使用以下命令：
```bash
pip install -U langgraph langchain-community langchain-mcp-adapters
```

## 2. 运行系统

### 2.1 启动 MCP 服务（可选，代码会自动启动）
代码中已经配置了自动启动 MCP 服务，所以您通常不需要手动启动。

### 2.2 运行 LangGraph 工作流
```bash
python ops_ticket_agent.py "您的报障信息"
```

例如：
```bash
python ops_ticket_agent.py "ERP系统无法正常登录，显示连接超时"
```

## 3. 常见问题

### 3.1 OllamaEndpointNotFoundError
- 确保 Ollama 服务正在运行
- 确保您已经拉取了正确的模型
- 检查模型名称是否正确（使用 `ollama list` 查看可用模型）

### 3.2 ModuleNotFoundError
- 确保所有依赖都已正确安装
- 尝试更新 pip：`pip install -U pip`

### 3.3 其他错误
- 查看日志文件 `ops_ticket_automation.log` 获取详细信息
- 检查网络连接
- 确保系统资源充足

## 4. 日志

系统会将所有操作记录到 `ops_ticket_automation.log` 文件中，包括：
- 用户请求
- 问题分类
- 系统状态查询
- 工单创建
- 人工处理通知

您可以查看这个文件来跟踪系统的处理过程。