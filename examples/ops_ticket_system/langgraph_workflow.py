#!/usr/bin/env python3
"""LangGraph Workflow for Ops Ticket Automation
This workflow:
1. Receives natural language issue reports from employees
2. Uses LLM to classify if it's an ops-related issue
3. Queries system status via MCP
4. Creates ops tickets automatically for confirmed issues
5. Notifies humans for unclassified issues
6. Archives all actions in logs
"""

import json
import logging
import time
from typing import Dict, Any, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_ollama import OllamaLLM

# Import our MCP server
from mcp_server import MCPServer


# Set up logging
logging.basicConfig(
    filename='ops_ticket_system.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    force=True
)
logger = logging.getLogger(__name__)


# Define state structure
class WorkflowState:
    """State structure for the workflow"""
    def __init__(self):
        self.issue_description: str = ""
        self.is_ops_issue: Optional[bool] = None
        self.confidence: float = 0.0
        self.system_status: Optional[Dict[str, Any]] = None
        self.ticket_created: bool = False
        self.ticket_info: Optional[Dict[str, Any]] = None
        self.human_notified: bool = False
        self.notification_info: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None


class OpsTicketWorkflow:
    """LangGraph workflow for ops ticket automation"""
    
    def __init__(self):
        # Initialize LLM (Ollama qwen3:0.6b)
        self.llm = OllamaLLM(
            model="qwen3:0.6b",
            temperature=0.1
        )
        
        # Initialize MCP server
        self.mcp = MCPServer()
        
        # Initialize memory first
        self.memory = MemorySaver()
        
        # Initialize LangGraph
        self.graph = self._build_graph()
        
        logger.info("OpsTicketWorkflow initialized successfully")
    
    def _build_graph(self):
        """Build the LangGraph workflow"""
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("classify_issue", self._classify_issue)
        workflow.add_node("query_system_status", self._query_system_status)
        workflow.add_node("create_ticket", self._create_ticket)
        workflow.add_node("notify_human", self._notify_human)
        
        # Add edges
        workflow.set_entry_point("classify_issue")
        workflow.add_conditional_edges(
            "classify_issue",
            self._should_process_as_ops,
            {
                True: "query_system_status",
                False: "notify_human"
            }
        )
        workflow.add_edge("query_system_status", "create_ticket")
        workflow.add_edge("create_ticket", END)
        workflow.add_edge("notify_human", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _classify_issue(self, state: WorkflowState) -> WorkflowState:
        """Classify if the issue is ops-related using LLM"""
        logger.info(f"Classifying issue: {state.issue_description[:100]}...")
        
        prompt = f"""
        You are an AI assistant specialized in IT operations. Your task is to determine if a reported issue is an operations-related problem.
        
        Issue description: {state.issue_description}
        
        Please analyze this issue and respond with a JSON object containing:
        - is_ops_issue: boolean (true if it's an ops-related issue, false otherwise)
        - confidence: number between 0 and 1 indicating your confidence
        - explanation: brief explanation of your classification
        
        Ops-related issues typically include:
        - System outages or performance problems
        - Server errors or crashes
        - Database issues
        - Network problems
        - Application deployment failures
        - Infrastructure-related errors
        - Monitoring alerts
        
        Non-ops issues typically include:
        - General questions
        - Feature requests
        - Account management
        - Billing inquiries
        - Personal software issues
        """
        
        try:
            response = self.llm.invoke(prompt)
            logger.info(f"LLM response received: {response[:200]}...")
            
            # Parse JSON response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                result = json.loads(json_str)
                
                state.is_ops_issue = result.get("is_ops_issue", False)
                state.confidence = result.get("confidence", 0.0)
                
                logger.info(f"Issue classified as ops-related: {state.is_ops_issue}, confidence: {state.confidence}")
            else:
                logger.warning("Could not parse LLM response as JSON, defaulting to false")
                state.is_ops_issue = False
                state.confidence = 0.5
                
        except Exception as e:
            logger.error(f"Error classifying issue: {str(e)}")
            state.error = str(e)
            state.is_ops_issue = False
            state.confidence = 0.0
        
        return state
    
    def _should_process_as_ops(self, state: WorkflowState) -> bool:
        """Determine if we should process as ops issue"""
        return state.is_ops_issue and state.confidence > 0.7
    
    def _query_system_status(self, state: WorkflowState) -> WorkflowState:
        """Query system status via MCP"""
        logger.info("Querying system status via MCP")
        
        try:
            result = self.mcp.query_system_status()
            state.system_status = result
            logger.info("System status retrieved successfully")
        except Exception as e:
            logger.error(f"Error querying system status: {str(e)}")
            state.error = str(e)
        
        return state
    
    def _create_ticket(self, state: WorkflowState) -> WorkflowState:
        """Create ops ticket via MCP"""
        logger.info("Creating ops ticket via MCP")
        
        try:
            # Extract key information for ticket
            ticket_title = f"Ops Issue: {state.issue_description[:50]}..."
            ticket_description = f"""Issue reported: {state.issue_description}

System status at time of report:
{json.dumps(state.system_status, indent=2)}
            """
            
            result = self.mcp.create_ops_ticket(
                title=ticket_title,
                description=ticket_description,
                priority="high" if "urgent" in state.issue_description.lower() or "down" in state.issue_description.lower() else "medium"
            )
            
            state.ticket_created = result.get("success", False)
            state.ticket_info = result.get("data")
            
            if state.ticket_created:
                logger.info(f"Ticket created successfully: {state.ticket_info['ticket_id']}")
            else:
                logger.error("Failed to create ticket")
                
        except Exception as e:
            logger.error(f"Error creating ticket: {str(e)}")
            state.error = str(e)
            state.ticket_created = False
        
        return state
    
    def _notify_human(self, state: WorkflowState) -> WorkflowState:
        """Notify human for manual processing via MCP"""
        logger.info("Notifying human for manual processing")
        
        try:
            result = self.mcp.notify_human(
                message="Unclassified issue requires manual review",
                issue_description=state.issue_description
            )
            
            state.human_notified = result.get("success", False)
            state.notification_info = result.get("data")
            
            if state.human_notified:
                logger.info(f"Human notified successfully: {state.notification_info['notification_id']}")
            else:
                logger.error("Failed to notify human")
                
        except Exception as e:
            logger.error(f"Error notifying human: {str(e)}")
            state.error = str(e)
            state.human_notified = False
        
        return state
    
    def run(self, issue_description: str) -> Dict[str, Any]:
        """Run the workflow with a new issue report"""
        logger.info(f"Starting workflow for issue: {issue_description[:100]}...")
        
        initial_state = WorkflowState()
        initial_state.issue_description = issue_description
        
        config = {"configurable": {"thread_id": f"ops-ticket-{int(time.time())}"}}
        
        # Execute workflow
        final_state = None
        for state in self.graph.stream(initial_state, config):
            for node, value in state.items():
                logger.info(f"Processed node: {node}")
                final_state = value
        
        # Generate result summary
        result = {
            "issue_description": issue_description,
            "is_ops_issue": final_state.is_ops_issue,
            "ticket_created": final_state.ticket_created,
            "human_notified": final_state.human_notified,
            "error": final_state.error
        }
        
        if final_state.ticket_info:
            result["ticket_info"] = final_state.ticket_info
        
        if final_state.notification_info:
            result["notification_info"] = final_state.notification_info
        
        logger.info(f"Workflow completed: {json.dumps(result, indent=2)}")
        
        return result


# Test the workflow if run directly
if __name__ == "__main__":
    print("Initializing Ops Ticket Workflow...")
    workflow = OpsTicketWorkflow()
    
    print("\n=== Testing with ops-related issue ===")
    issue1 = "The database is responding slowly and causing application timeouts"
    result1 = workflow.run(issue1)
    print("Result:", json.dumps(result1, indent=2))
    
    print("\n=== Testing with non-ops issue ===")
    issue2 = "I need help resetting my password"
    result2 = workflow.run(issue2)
    print("Result:", json.dumps(result2, indent=2))
    
    print("\n=== Testing with urgent ops issue ===")
    issue3 = "The main web server is down! All users are experiencing errors"
    result3 = workflow.run(issue3)
    print("Result:", json.dumps(result3, indent=2))
    
    print("\nWorkflow test complete! Check ops_ticket_system.log for details.")