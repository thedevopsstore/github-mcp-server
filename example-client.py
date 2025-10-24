#!/usr/bin/env python3
"""
Example client for GitHub MCP HTTP Server

This demonstrates how to connect to the GitHub MCP HTTP server using
Server-Sent Events (SSE) and JSON-RPC over HTTP.
"""

import json
import requests
import threading
import time
import uuid
from typing import Dict, Any, Optional


class GitHubMCPClient:
    """Client for GitHub MCP HTTP Server using SSE and JSON-RPC"""
    
    def __init__(self, base_url: str, base_path: str = "/mcp"):
        self.base_url = base_url.rstrip('/')
        self.base_path = base_path.rstrip('/')
        self.session_id = str(uuid.uuid4())
        self.sse_url = f"{self.base_url}{self.base_path}/sse"
        self.message_url = f"{self.base_url}{self.base_path}/message"
        self.request_id = 0
        self.responses = {}
        self.sse_thread = None
        self.running = False
        
    def _get_next_id(self) -> int:
        """Get next request ID"""
        self.request_id += 1
        return self.request_id
    
    def _send_jsonrpc_request(self, method: str, params: Dict[str, Any] = None) -> int:
        """Send a JSON-RPC request and return the request ID"""
        request_id = self._get_next_id()
        
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method
        }
        
        if params:
            payload["params"] = params
            
        # Send request
        response = requests.post(
            f"{self.message_url}?sessionId={self.session_id}",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 202:
            raise Exception(f"Request failed with status {response.status_code}: {response.text}")
            
        return request_id
    
    def _handle_sse_event(self, event_type: str, data: str):
        """Handle incoming SSE events"""
        if event_type == "endpoint":
            print(f"📡 Received endpoint: {data}")
        elif event_type == "message":
            try:
                message = json.loads(data)
                if "id" in message:
                    request_id = message["id"]
                    self.responses[request_id] = message
                    print(f"📨 Received response for request {request_id}")
                else:
                    print(f"📢 Received notification: {message}")
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse message: {e}")
        else:
            print(f"🔔 Received event: {event_type} - {data}")
    
    def _sse_worker(self):
        """Worker thread for handling SSE connection"""
        try:
            response = requests.get(self.sse_url, stream=True)
            response.raise_for_status()
            
            print(f"🔗 Connected to SSE endpoint: {self.sse_url}")
            
            for line in response.iter_lines(decode_unicode=True):
                if not self.running:
                    break
                    
                if line.startswith("event: "):
                    event_type = line[7:]
                elif line.startswith("data: "):
                    data = line[6:]
                    self._handle_sse_event(event_type, data)
                elif line == "":
                    # Empty line indicates end of event
                    pass
                else:
                    print(f"📝 SSE line: {line}")
                    
        except Exception as e:
            print(f"❌ SSE connection error: {e}")
        finally:
            print("🔌 SSE connection closed")
    
    def connect(self):
        """Connect to the MCP server"""
        if self.running:
            return
            
        self.running = True
        self.sse_thread = threading.Thread(target=self._sse_worker, daemon=True)
        self.sse_thread.start()
        
        # Wait a moment for connection to establish
        time.sleep(1)
    
    def disconnect(self):
        """Disconnect from the MCP server"""
        self.running = False
        if self.sse_thread:
            self.sse_thread.join(timeout=5)
    
    def initialize(self) -> Dict[str, Any]:
        """Initialize the MCP connection"""
        request_id = self._send_jsonrpc_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "roots": {"listChanged": True},
                "sampling": {}
            },
            "clientInfo": {
                "name": "python-example-client",
                "version": "1.0.0"
            }
        })
        
        # Wait for response
        return self._wait_for_response(request_id)
    
    def list_tools(self) -> Dict[str, Any]:
        """List available tools"""
        request_id = self._send_jsonrpc_request("tools/list")
        return self._wait_for_response(request_id)
    
    def list_resources(self) -> Dict[str, Any]:
        """List available resources"""
        request_id = self._send_jsonrpc_request("resources/list")
        return self._wait_for_response(request_id)
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        """Call a specific tool"""
        params = {"name": tool_name}
        if arguments:
            params["arguments"] = arguments
            
        request_id = self._send_jsonrpc_request("tools/call", params)
        return self._wait_for_response(request_id)
    
    def _wait_for_response(self, request_id: int, timeout: float = 10.0) -> Dict[str, Any]:
        """Wait for a response to a specific request"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if request_id in self.responses:
                response = self.responses.pop(request_id)
                if "error" in response:
                    raise Exception(f"Request failed: {response['error']}")
                return response.get("result", {})
            time.sleep(0.1)
        
        raise Exception(f"Request {request_id} timed out after {timeout} seconds")


def main():
    """Example usage of the GitHub MCP HTTP Client"""
    
    # Configuration
    SERVER_URL = "http://localhost:8080"
    BASE_PATH = "/mcp"
    
    print("🚀 GitHub MCP HTTP Client Example")
    print("=" * 40)
    
    # Create client
    client = GitHubMCPClient(SERVER_URL, BASE_PATH)
    
    try:
        # Connect to server
        print("🔗 Connecting to server...")
        client.connect()
        
        # Initialize connection
        print("🔧 Initializing connection...")
        init_result = client.initialize()
        print(f"✅ Initialized: {json.dumps(init_result, indent=2)}")
        
        # List available tools
        print("\n📋 Listing available tools...")
        tools_result = client.list_tools()
        tools = tools_result.get("tools", [])
        print(f"✅ Found {len(tools)} tools:")
        for tool in tools[:5]:  # Show first 5 tools
            print(f"  - {tool.get('name', 'Unknown')}: {tool.get('description', 'No description')}")
        
        # List available resources
        print("\n📁 Listing available resources...")
        resources_result = client.list_resources()
        resources = resources_result.get("resources", [])
        print(f"✅ Found {len(resources)} resources:")
        for resource in resources[:5]:  # Show first 5 resources
            print(f"  - {resource.get('uri', 'Unknown')}: {resource.get('name', 'No name')}")
        
        # Example: Get current user info
        print("\n👤 Getting current user info...")
        try:
            user_result = client.call_tool("get_me")
            print(f"✅ User info: {json.dumps(user_result, indent=2)}")
        except Exception as e:
            print(f"❌ Failed to get user info: {e}")
        
        # Example: List repositories
        print("\n📚 Listing repositories...")
        try:
            repos_result = client.call_tool("list_repositories", {
                "perPage": 5,
                "sort": "updated"
            })
            print(f"✅ Repositories: {json.dumps(repos_result, indent=2)}")
        except Exception as e:
            print(f"❌ Failed to list repositories: {e}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        # Disconnect
        print("\n🔌 Disconnecting...")
        client.disconnect()
        print("✅ Disconnected")


if __name__ == "__main__":
    main()