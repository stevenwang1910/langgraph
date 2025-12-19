# 运维工单自动创建系统

基于 LangGraph 和 MCP (Model Context Protocol) 实现的运维工单自动创建系统。员工可以用自然语言报障，系统会自动判断是否是运维问题，查询相关系统状态，按规则创建运维工单，无法判断的问题会交给人工处理。

## 功能特性

- 🤖 **智能分类**: 使用本地 Ollama 模型 (qwen3:0.6b) 自动识别运维相关问题
- 🔍 **系统状态查询**: 通过 MCP 服务查询内部系统状态
- 📝 **自动工单创建**: 对于确认的运维问题自动创建工单
- 👤 **人工处理**: 无法判断的问题通知人工处理
- 📊 **日志存档**: 完整的流程日志记录

## 技术栈

- **LangGraph**: 工作流管理和状态追踪
- **Ollama (qwen3:0.6b)**: 本地 LLM 模型用于自然语言处理
- **MCP (Model Context Protocol)**: 内部系统交互协议
- **Python**: 主要开发语言

## 项目结构

```
ops_ticket_system/
├── mcp_server.py          # MCP 服务端（Mock 数据）
├── langgraph_workflow.py  # LangGraph 工作流定义
├── main.py                # 系统主入口
├── requirements.txt       # Python 依赖
└── README.md              # 项目文档
```

## 安装与运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Ollama

确保您的系统已安装 Ollama，并下载 qwen3:0.6b 模型：

```bash
# 安装 Ollama（请参考官方文档）
ollama pull qwen3:0.6b
```

### 3. 运行系统

#### 方式 1: 通过命令行参数

```bash
python main.py "The database is responding slowly"
```

#### 方式 2: 交互式输入

```bash
python main.py
```

然后按照提示输入问题描述。

## 工作流

1. **问题提交**: 员工用自然语言描述问题
2. **智能分类**: LLM 模型判断是否是运维问题
3. **系统查询**: 通过 MCP 查询相关系统状态
4. **工单创建**: 对于运维问题自动创建工单
5. **人工处理**: 无法判断的问题通知人工
6. **日志存档**: 所有操作记录到日志文件

## 配置

### LLM 模型

默认使用 Ollama 的 `qwen3:0.6b` 模型。如需更改，请在 `langgraph_workflow.py` 中修改：

```python
self.llm = Ollama(
    model="qwen3:0.6b",
    temperature=0.1
)
```

### 日志

日志默认保存在 `ops_ticket_system.log` 文件中，包含完整的流程记录。

## 示例

### 运维问题示例

输入：
```
The main web server is down and users are getting 500 errors
```

输出：
```json
{
  "issue_description": "The main web server is down and users are getting 500 errors",
  "is_ops_issue": true,
  "ticket_created": true,
  "human_notified": false,
  "error": null,
  "ticket_info": {
    "ticket_id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Ops Issue: The main web server is down and users are getting 500 errors",
    "description": "Issue reported: The main web server is down and users are getting 500 errors\n\nSystem status...",
    "priority": "high",
    "assignee": "ops-team",
    "status": "open",
    "created_at": "2024-01-01 12:00:00",
    "created_by": "ai-assistant"
  }
}
```

### 非运维问题示例

输入：
```
I need help resetting my password for the HR system
```

输出：
```json
{
  "issue_description": "I need help resetting my password for the HR system",
  "is_ops_issue": false,
  "ticket_created": false,
  "human_notified": true,
  "error": null,
  "notification_info": {
    "notification_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
    "message": "Unclassified issue requires manual review",
    "issue_description": "I need help resetting my password for the HR system",
    "status": "sent",
    "sent_at": "2024-01-01 12:00:00"
  }
}
```

## 注意事项

- 确保 Ollama 服务正在运行且 qwen3:0.6b 模型已下载
- 日志文件会不断增长，建议定期清理
- 目前 MCP 服务使用 Mock 数据，生产环境需要连接真实的内部系统
- 分类准确性取决于 LLM 模型的能力，可以根据实际需求调整模型或提示词

## 扩展

- 添加更多系统状态查询接口
- 集成真实的工单系统 API
- 增加问题优先级自动判断
- 添加历史问题学习功能
- 支持多语言问题描述

## 许可证

MIT