#!/usr/bin/env python3
"""运维工单自动创建代理 - 使用 LangGraph 和 MCP"""

import asyncio
import logging
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END
try:
    from langchain_ollama import OllamaLLM as Ollama
except ImportError:
    from langchain_community.llms import Ollama
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.prompts import PromptTemplate

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ops_ticket_automation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 定义状态结构
class OpsTicketState(TypedDict):
    user_input: str
    is_ops_issue: bool | None
    system_status: dict | None
    ticket_created: bool
    ticket_details: dict | None
    human_notified: bool
    processing_log: Annotated[list, operator.add]

# 初始化模型
# 使用更常见的模型名称作为备选，避免用户没有特定模型的问题
model = Ollama(model="qwen3:0.6b", temperature=0)

# 初始化 MCP 客户端
mcp_client = MultiServerMCPClient({
    "ops-tools": {
        "command": "python",
        "args": ["c:\\1217-rule\\langgraph\\01\\examples\\ops_ticket_automation\\mcp_server.py"],
        "transport": "stdio",
    }
})

# 定义提示词模板
classification_prompt = PromptTemplate(
    input_variables=["user_input"],
    template="""
你是一个运维问题分类专家。请判断用户的输入是否是一个运维相关的问题或故障报告。

运维问题包括但不限于：
- 服务器故障或性能问题
- 网络问题
- 数据库问题
- 应用程序错误
- 系统访问问题
- 服务不可用

非运维问题包括：
- 一般性咨询
- 人事问题
- 财务问题
- 与技术运维无关的问题

请仅返回 'yes' 或 'no'，表示是否是运维问题。

用户输入：{user_input}
"""
)

ticket_title_prompt = PromptTemplate(
    input_variables=["user_input"],
    template="""
请为以下运维问题生成一个简洁的工单标题（不超过 50 字）：

{user_input}
"""
)

# 分类节点：判断是否为运维问题
async def classify_issue(state: OpsTicketState) -> dict:
    logger.info("开始分类用户问题")
    
    prompt = classification_prompt.format(user_input=state["user_input"])
    response = model.invoke(prompt)
    is_ops = response.strip().lower() == "yes"
    
    logger.info(f"问题分类结果: {'运维问题' if is_ops else '非运维问题'}")
    
    return {
        "is_ops_issue": is_ops,
        "processing_log": [f"分类结果: {'运维问题' if is_ops else '非运维问题'}"]
    }

# 查询系统状态节点
async def query_system_status(state: OpsTicketState) -> dict:
    logger.info("查询相关系统状态")
    
    tools = await mcp_client.get_tools()
    get_status_tool = next(t for t in tools if t.name == "get_system_status")
    
    # 这里简化处理，实际可以根据用户问题智能选择要查询的系统
    result = await get_status_tool.ainvoke({})
    
    logger.info(f"系统状态查询结果: {result}")
    
    # 处理 MCP 工具返回的数据结构
    import json
    if isinstance(result, list) and len(result) > 0:
        result_text = result[0]['text']
        result = json.loads(result_text)
    
    logger.info("系统状态查询完成")
    
    return {
        "system_status": result,
        "processing_log": ["系统状态查询完成"]
    }

# 创建工单节点
async def create_ticket(state: OpsTicketState) -> dict:
    logger.info("创建运维工单")
    
    tools = await mcp_client.get_tools()
    create_ticket_tool = next(t for t in tools if t.name == "create_ops_ticket")
    
    # 生成工单标题
    title_prompt = ticket_title_prompt.format(user_input=state["user_input"])
    title = model.invoke(title_prompt).strip()
    
    # 创建工单
    result = await create_ticket_tool.ainvoke({
        "title": title,
        "description": state["user_input"],
        "priority": "high" if "紧急" in state["user_input"] else "medium",
        "category": "系统故障" if "故障" in state["user_input"] else "运维请求"
    })
    
    logger.info(f"MCP 工具返回结果: {result}")
    logger.info(f"结果类型: {type(result)}")
    
    # 处理 MCP 工具返回的数据结构
    import json
    if isinstance(result, list) and len(result) > 0:
        # 解析返回的文本数据
        result_text = result[0]['text']
        result = json.loads(result_text)
    
    logger.info(f"工单创建成功: {result['data']['ticket_id']}")
    
    return {
        "ticket_created": True,
        "ticket_details": result,
        "processing_log": [f"工单创建成功: ID {result['data']['ticket_id']}"]
    }

# 通知人工节点
async def notify_human(state: OpsTicketState) -> dict:
    logger.info("通知人工处理")
    
    tools = await mcp_client.get_tools()
    notify_tool = next(t for t in tools if t.name == "notify_human_agent")
    
    result = await notify_tool.ainvoke({
        "message": f"无法自动处理的请求: {state['user_input']}",
        "urgency": "medium"
    })
    
    logger.info(f"人工通知结果: {result}")
    
    # 处理 MCP 工具返回的数据结构
    import json
    if isinstance(result, list) and len(result) > 0:
        result_text = result[0]['text']
        result = json.loads(result_text)
    
    return {
        "human_notified": True,
        "processing_log": ["已通知人工处理"]
    }

# 条件分支函数
def should_process_ops(state: OpsTicketState) -> str:
    if state["is_ops_issue"]:
        return "query_system"
    else:
        return "notify_human"

# 构建工作流
builder = StateGraph(OpsTicketState)

# 添加节点
builder.add_node("classify", classify_issue)
builder.add_node("query_system", query_system_status)
builder.add_node("create_ticket", create_ticket)
builder.add_node("notify_human", notify_human)

# 定义边
builder.add_edge(START, "classify")
builder.add_conditional_edges(
    "classify",
    should_process_ops,
    {
        "query_system": "query_system",
        "notify_human": "notify_human"
    }
)
builder.add_edge("query_system", "create_ticket")
builder.add_edge("create_ticket", END)
builder.add_edge("notify_human", END)

# 编译图
workflow = builder.compile()

# 运行工作流
async def run_ops_ticket_workflow(user_input: str):
    logger.info(f"处理用户请求: {user_input}")
    
    result = await workflow.ainvoke({
        "user_input": user_input,
        "is_ops_issue": None,
        "system_status": None,
        "ticket_created": False,
        "ticket_details": None,
        "human_notified": False,
        "processing_log": [f"开始处理请求: {user_input}"]
    })
    
    logger.info("工作流处理完成")
    return result

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        user_input = sys.argv[1]
    else:
        user_input = "服务器 2 响应缓慢，请求处理延迟很高"
    
    print(f"处理请求: {user_input}")
    print("=" * 50)
    
    result = asyncio.run(run_ops_ticket_workflow(user_input))
    
    print("\n处理结果:")
    print(f"是否运维问题: {result['is_ops_issue']}")
    print(f"工单已创建: {result['ticket_created']}")
    if result['ticket_details']:
        print(f"工单 ID: {result['ticket_details']['data']['ticket_id']}")
        print(f"工单标题: {result['ticket_details']['data']['title']}")
    print(f"已通知人工: {result['human_notified']}")
    print("\n处理日志:")
    for log in result['processing_log']:
        print(f"  - {log}")
