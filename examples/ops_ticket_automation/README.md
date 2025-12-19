# 运维工单自动创建系统

一个使用 LangGraph 和 MCP 实现的运维工单自动创建功能，支持员工用自然语言报障，系统自动判断并处理。

## 功能特性

- **智能分类**：使用本地 Ollama 模型（qwen3.0:06.b）自动判断是否为运维问题
- **系统状态查询**：通过 MCP 服务查询内部系统状态
- **自动工单创建**：符合条件的运维问题自动创建工单
- **人工处理**：无法自动处理的问题通知人工
- **完整日志**：所有操作都有详细日志记录

## 架构

- **LangGraph**：负责工作流管理和决策判断
- **MCP (Model Context Protocol)**：提供工具服务，用于查询系统状态、创建工单和通知人工
- **Ollama**：本地大语言模型，用于自然语言处理

## 安装依赖

```bash
pip install langgraph langchain-community langchain-mcp-adapters mcp
```

确保你已经安装了 Ollama 并下载了 qwen3.0:06.b 模型：

```bash
ollama pull qwen3.0:06.b
```

## 使用方法

### 1. 运行 MCP 服务（可选，会被自动启动）

MCP 服务会被 LangGraph 工作流自动启动，但你也可以手动运行：

```bash
cd examples/ops_ticket_automation
python mcp_server.py
```

### 2. 运行 LangGraph 工作流

```bash
cd examples/ops_ticket_automation
python ops_ticket_agent.py "你的报障信息"
```

### 示例

运行示例报障：

```bash
python ops_ticket_agent.py "服务器 2 响应缓慢，请求处理延迟很高"
```

## 文件结构

```
ops_ticket_automation/
├── mcp_server.py      # MCP 服务端代码，提供工具
├── ops_ticket_agent.py # LangGraph 工作流
├── README.md          # 说明文档
└── ops_ticket_automation.log # 日志文件
```

## 日志

所有操作都会被记录在 `ops_ticket_automation.log` 文件中，包括：
- 用户请求
- 分类结果
- 系统状态查询
- 工单创建
- 人工通知

## 扩展

你可以通过修改以下文件来扩展功能：

- `mcp_server.py`：添加更多系统状态查询或工单处理工具
- `ops_ticket_agent.py`：调整分类逻辑或工作流步骤
- 修改提示词模板以提高分类准确性
