#!/usr/bin/env python3
"""MCP 服务 - 用于运维工单系统的工具服务"""

from mcp.server.fastmcp import FastMCP
import json
import datetime
import logging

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

mcp = FastMCP("OpsTicketAutomation")

# Mock 系统状态数据
SYSTEM_STATUS_DATA = {
    "server-1": {"status": "healthy", "load": 0.4, "last_check": "2024-01-01T12:00:00"},
    "server-2": {"status": "degraded", "load": 0.9, "last_check": "2024-01-01T12:00:00"},
    "database": {"status": "healthy", "connections": 150, "last_check": "2024-01-01T12:00:00"},
    "api-gateway": {"status": "healthy", "response_time": 120, "last_check": "2024-01-01T12:00:00"}
}

# Mock 工单数据
TICKETS = []
NEXT_TICKET_ID = 1

@mcp.tool()
def get_system_status(system_name: str = None) -> dict:
    """获取系统状态信息
    
    Args:
        system_name: 可选，系统名称（如 "server-1", "database" 等）
    
    Returns:
        系统状态信息
    """
    logger.info(f"查询系统状态: {system_name}")
    
    if not system_name:
        return {"status": "success", "data": SYSTEM_STATUS_DATA}
    
    if system_name in SYSTEM_STATUS_DATA:
        return {"status": "success", "data": {system_name: SYSTEM_STATUS_DATA[system_name]}}
    else:
        return {"status": "error", "message": f"系统 {system_name} 不存在"}

@mcp.tool()
def create_ops_ticket(title: str, description: str, priority: str = "medium", category: str = "general") -> dict:
    """创建运维工单
    
    Args:
        title: 工单标题
        description: 工单详细描述
        priority: 优先级（low/medium/high）
        category: 工单分类
    
    Returns:
        工单创建结果
    """
    global NEXT_TICKET_ID
    
    ticket = {
        "ticket_id": NEXT_TICKET_ID,
        "title": title,
        "description": description,
        "priority": priority,
        "category": category,
        "status": "open",
        "created_at": datetime.datetime.now().isoformat(),
        "created_by": "auto-agent"
    }
    
    TICKETS.append(ticket)
    NEXT_TICKET_ID += 1
    
    logger.info(f"创建运维工单: {ticket['ticket_id']} - {title}")
    
    return {"status": "success", "data": ticket}

@mcp.tool()
def notify_human_agent(message: str, urgency: str = "medium") -> dict:
    """通知人工处理
    
    Args:
        message: 通知消息
        urgency: 紧急程度（low/medium/high）
    
    Returns:
        通知结果
    """
    logger.info(f"通知人工处理: {message} (urgency: {urgency})")
    
    return {"status": "success", "data": {"message": message, "urgency": urgency, "notified": True}}

if __name__ == "__main__":
    logger.info("启动运维工单 MCP 服务")
    mcp.run(transport="stdio")
