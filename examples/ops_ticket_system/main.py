#!/usr/bin/env python3
"""Main entry point for Ops Ticket Automation System
This script provides a simple interface to submit issue reports and
run the automated workflow for creating ops tickets.
"""

import json
import sys
from langgraph_workflow import OpsTicketWorkflow


def main():
    """Main function"""
    print("=" * 60)
    print("        Ops Ticket Automation System")
    print("=" * 60)
    print()
    
    # Initialize workflow
    print("Initializing system...")
    workflow = OpsTicketWorkflow()
    print("System initialized successfully!")
    print()
    
    # Get issue description from user
    if len(sys.argv) > 1:
        issue = " ".join(sys.argv[1:])
    else:
        print("Please enter the issue description:")
        issue = input("> ")
    
    if not issue.strip():
        print("Error: Issue description cannot be empty")
        return 1
    
    print()
    print(f"Processing issue: {issue}")
    print()
    
    # Run workflow
    result = workflow.run(issue)
    
    print()
    print("=" * 60)
    print("               Result")
    print("=" * 60)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())