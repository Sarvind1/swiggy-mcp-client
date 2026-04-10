# MCP Configuration Guide for Python

## Overview
This guide explains how to call MCP (Model Context Protocol) servers from Python, including authentication and request formats.

## MCP Server Configuration Structure

### 1. Configuration Location
MCP servers are typically configured in:
- **Desktop App**: `~/.claude/mcp_settings.json` (or similar)
- **Environment Variables**: Can be set via `CLAUDE_MCP_CONFIG`

### 2. Basic Configuration Format
```json
{
  "mcpServers": {
    "server-name": {
      "command": "node",
      "args": ["/path/to/server/index.js"],
      "env": {
        "API_KEY": "your-api-key-here"
      }
    }
  }
}
```

## MCP Protocol Details

### Connection Types

#### 1. **Stdio-based MCP Servers** (Most Common)
These servers communicate via stdin/stdout:

```python
import subprocess
import json

class MCPClient:
    def __init__(self, command, args=None, env=None):
        self.process = subprocess.Popen(
            [command] + (args or []),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            bufsize=1
        )

    def send_request(self, method, params=None):
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or {}
        }
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()

        response = self.process.stdout.readline()
        return json.loads(response)

    def initialize(self):
        return self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "python-mcp-client",
                "version": "1.0.0"
            }
        })

    def list_tools(self):
        return self.send_request("tools/list")

    def call_tool(self, tool_name, arguments):
        return self.send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })

    def close(self):
        self.process.terminate()

# Example usage
client = MCPClient("node", ["/path/to/mcp-server/index.js"])
init_response = client.initialize()
tools = client.list_tools()
result = client.call_tool("tool_name", {"param": "value"})
client.close()
```

#### 2. **HTTP-based MCP Servers**
Some MCP servers use HTTP:

```python
import requests
import json

class HTTPMCPClient:
    def __init__(self, base_url, auth_token=None):
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json"
        }
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def send_request(self, method, params=None):
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or {}
        }
        response = requests.post(
            self.base_url,
            headers=self.headers,
            json=payload
        )
        return response.json()

    def initialize(self):
        return self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "python-http-mcp-client",
                "version": "1.0.0"
            }
        })

    def list_tools(self):
        return self.send_request("tools/list")

    def call_tool(self, tool_name, arguments):
        return self.send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })

# Example usage
client = HTTPMCPClient("http://localhost:3000/mcp", "your-auth-token")
init_response = client.initialize()
tools = client.list_tools()
result = client.call_tool("tool_name", {"param": "value"})
```

## Common MCP Methods

### Initialization
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "capabilities": {},
    "clientInfo": {
      "name": "your-client-name",
      "version": "1.0.0"
    }
  }
}
```

### List Available Tools
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list",
  "params": {}
}
```

### Call a Tool
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "tool_name",
    "arguments": {
      "param1": "value1",
      "param2": "value2"
    }
  }
}
```

### List Resources
```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "resources/list",
  "params": {}
}
```

### Read a Resource
```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "method": "resources/read",
  "params": {
    "uri": "resource://path/to/resource"
  }
}
```

## Capturing Live MCP Configuration

### Method 1: Using DevTools (Claude in Chrome)
1. Open Chrome DevTools (F12)
2. Go to **Network** tab
3. Filter by "Fetch/XHR" or "WS" (WebSocket)
4. Trigger an MCP action in Claude
5. Look for requests to MCP endpoints
6. Inspect:
   - Request URL
   - Headers (especially Authorization)
   - Request payload
   - Response format

### Method 2: Check Claude Desktop Configuration
Look in these locations:

**macOS:**
```bash
cat ~/Library/Application\ Support/Claude/mcp_settings.json
```

**Linux:**
```bash
cat ~/.config/Claude/mcp_settings.json
```

**Windows:**
```powershell
type %APPDATA%\Claude\mcp_settings.json
```

### Method 3: Use Process Monitoring
```bash
# On Linux/macOS
ps aux | grep mcp
lsof -p <pid>  # Check file descriptors and network connections

# Monitor stdio communication
strace -p <pid> -e read,write
```

## Authentication Patterns

### 1. Environment Variables
```python
import os
env = {
    "API_KEY": os.getenv("YOUR_API_KEY"),
    "AUTH_TOKEN": os.getenv("AUTH_TOKEN")
}
```

### 2. Bearer Token
```python
headers = {
    "Authorization": f"Bearer {token}"
}
```

### 3. API Key Header
```python
headers = {
    "X-API-Key": api_key
}
```

### 4. OAuth 2.0
```python
# Get token first
token_response = requests.post("https://oauth-provider.com/token", data={
    "grant_type": "client_credentials",
    "client_id": client_id,
    "client_secret": client_secret
})
access_token = token_response.json()["access_token"]

# Use in requests
headers = {
    "Authorization": f"Bearer {access_token}"
}
```

## Example: Complete MCP Client

```python
import subprocess
import json
import sys
from typing import Dict, List, Any, Optional

class MCPClient:
    def __init__(self, command: str, args: Optional[List[str]] = None,
                 env: Optional[Dict[str, str]] = None):
        """Initialize MCP client with server command."""
        self.command = command
        self.args = args or []
        self.env = env
        self.process = None
        self.request_id = 0

    def start(self):
        """Start the MCP server process."""
        self.process = subprocess.Popen(
            [self.command] + self.args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=self.env,
            text=True,
            bufsize=1
        )

    def _send_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """Send JSON-RPC request to MCP server."""
        if not self.process:
            raise RuntimeError("MCP server not started")

        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }

        # Send request
        request_str = json.dumps(request) + "\n"
        self.process.stdin.write(request_str)
        self.process.stdin.flush()

        # Read response
        response_str = self.process.stdout.readline()
        if not response_str:
            stderr = self.process.stderr.read()
            raise RuntimeError(f"No response from server. stderr: {stderr}")

        response = json.loads(response_str)

        if "error" in response:
            raise RuntimeError(f"MCP Error: {response['error']}")

        return response.get("result", {})

    def initialize(self) -> Dict:
        """Initialize connection with MCP server."""
        return self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "clientInfo": {
                "name": "python-mcp-client",
                "version": "1.0.0"
            }
        })

    def list_tools(self) -> List[Dict]:
        """Get list of available tools from server."""
        result = self._send_request("tools/list")
        return result.get("tools", [])

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on the MCP server."""
        result = self._send_request("tools/call", {
            "name": name,
            "arguments": arguments
        })
        return result

    def list_resources(self) -> List[Dict]:
        """Get list of available resources."""
        result = self._send_request("resources/list")
        return result.get("resources", [])

    def read_resource(self, uri: str) -> Dict:
        """Read a specific resource."""
        return self._send_request("resources/read", {
            "uri": uri
        })

    def close(self):
        """Close connection and terminate server."""
        if self.process:
            self.process.terminate()
            self.process.wait(timeout=5)
            self.process = None

# Example usage
if __name__ == "__main__":
    # Example with a Node.js MCP server
    client = MCPClient(
        command="node",
        args=["/path/to/mcp-server/index.js"],
        env={
            "API_KEY": "your-api-key"
        }
    )

    try:
        client.start()

        # Initialize
        init_result = client.initialize()
        print("Initialized:", init_result)

        # List tools
        tools = client.list_tools()
        print("Available tools:", tools)

        # Call a tool
        if tools:
            tool_name = tools[0]["name"]
            result = client.call_tool(tool_name, {"param": "value"})
            print(f"Tool result: {result}")

    finally:
        client.close()
```

## Tips for Debugging

1. **Enable verbose logging:**
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

2. **Monitor stderr:**
   ```python
   stderr_output = client.process.stderr.read()
   print("Server errors:", stderr_output)
   ```

3. **Use timeouts:**
   ```python
   response = client.process.stdout.readline(timeout=10)
   ```

4. **Validate JSON-RPC:**
   - Always check for "jsonrpc": "2.0"
   - Include request "id" for matching responses
   - Handle "error" objects in responses

## Resources

- [MCP Specification](https://spec.modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Claude Agent SDK](https://github.com/anthropics/anthropic-agent-sdk)
