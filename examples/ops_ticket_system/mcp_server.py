#!/usr/bin/env python3
"""MCP (Model Context Protocol) Server for Ops Ticket System
This server provides mock implementations for:
1. Querying system status
2. Creating ops tickets
3. Notifying humans for manual processing
"""

import json
import time
from typing import Dict, Any, List
import uuid


class MCPServer:
    """Mock MCP Server for Ops Ticket System"""
    
    def __init__(self):
        # Mock system status data
        self.system_status = {
            "web_server": {"status": "healthy", "response_time": 120, "errors": 0},
            "database": {"status": "degraded", "response_time": 800, "errors": 5},
            "api_gateway": {"status": "healthy", "response_time": 250, "errors": 1},
            "monitoring": {"status": "healthy", "response_time": 100, "errors": 0}
        }
        
        # Mock tickets database
        self.tickets: List[Dict[str, Any]] = []
        
        # Mock human notifications
        self.notifications: List[Dict[str, Any]] = []
        
        print("MCP Server initialized with mock data")
    
    def query_system_status(self, system_name: str = None) -> Dict[str, Any]:
        """Query system status
        
        Args:
            system_name: Optional system name to query
            
        Returns:
            Status information
        """
        print(f"[MCP] Querying system status for: {system_name}")
        time.sleep(0.5)  # Simulate API call
        
        if system_name:
            if system_name in self.system_status:
                return {
                    "success": True,
                    "data": {system_name: self.system_status[system_name]}
                }
            else:
                return {
                    "success": False,
                    "error": f"System {system_name} not found"
                }
        
        return {
            "success": True,
            "data": self.system_status
        }
    
    def create_ops_ticket(self, title: str, description: str, priority: str = "medium", 
                         assignee: str = "ops-team") -> Dict[str, Any]:
        """Create an ops ticket
        
        Args:
            title: Ticket title
            description: Ticket description
            priority: Ticket priority (low/medium/high)
            assignee: Ticket assignee
            
        Returns:
            Ticket creation result
        """
        print(f"[MCP] Creating ops ticket: {title}")
        time.sleep(1)  # Simulate ticket creation
        
        ticket = {
            "ticket_id": str(uuid.uuid4()),
            "title": title,
            "description": description,
            "priority": priority,
            "assignee": assignee,
            "status": "open",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "created_by": "ai-assistant"
        }
        
        self.tickets.append(ticket)
        
        return {
            "success": True,
            "data": ticket
        }
    
    def notify_human(self, message: str, issue_description: str) -> Dict[str, Any]:
        """Notify human for manual processing
        
        Args:
            message: Notification message
            issue_description: Detailed issue description
            
        Returns:
            Notification result
        """
        print(f"[MCP] Notifying human: {message}")
        time.sleep(0.5)  # Simulate notification
        
        notification = {
            "notification_id": str(uuid.uuid4()),
            "message": message,
            "issue_description": issue_description,
            "status": "sent",
            "sent_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.notifications.append(notification)
        
        return {
            "success": True,
            "data": notification
        }
    
    def get_tickets(self) -> List[Dict[str, Any]]:
        """Get all tickets"""
        return self.tickets
    
    def get_notifications(self) -> List[Dict[str, Any]]:
        """Get all notifications"""
        return self.notifications


# If run directly, start a simple test server
if __name__ == "__main__":
    print("Starting MCP Server test...")
    mcp = MCPServer()
    
    # Test system status query
    print("\n1. Testing system status query:")
    result = mcp.query_system_status()
    print(json.dumps(result, indent=2))
    
    # Test ticket creation
    print("\n2. Testing ticket creation:")
    ticket_result = mcp.create_ops_ticket(
        "Database performance issue",
        "Database response time is 800ms, which is above threshold",
        "high",
        "db-team"
    )
    print(json.dumps(ticket_result, indent=2))
    
    # Test human notification
    print("\n3. Testing human notification:")
    notify_result = mcp.notify_human(
        "Unknown issue detected",
        "User reported a problem that AI cannot classify"
    )
    print(json.dumps(notify_result, indent=2))
    
    print("\nMCP Server test complete!")