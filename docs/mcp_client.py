#!/usr/bin/env python3
"""
MCP Client - A Python client for interacting with Model Context Protocol servers
"""

import subprocess
import json
import sys
import os
from typing import Dict, List, Any, Optional
import argparse


class MCPClient:
    """Client for communicating with MCP servers via stdio."""

    def __init__(self, command: str, args: Optional[List[str]] = None,
                 env: Optional[Dict[str, str]] = None, verbose: bool = False):
        """
        Initialize MCP client.

        Args:
            command: Command to start MCP server (e.g., 'node', 'python', 'npx')
            args: Arguments for the command
            env: Environment variables to pass to server
            verbose: Enable verbose logging
        """
        self.command = command
        self.args = args or []
        self.env = env or os.environ.copy()
        self.verbose = verbose
        self.process = None
        self.request_id = 0

    def start(self):
        """Start the MCP server process."""
        if self.verbose:
            print(f"Starting MCP server: {self.command} {' '.join(self.args)}")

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
            raise RuntimeError("MCP server not started. Call start() first.")

        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }

        if self.verbose:
            print(f"\n>>> Sending request:")
            print(json.dumps(request, indent=2))

        # Send request
        request_str = json.dumps(request) + "\n"
        try:
            self.process.stdin.write(request_str)
            self.process.stdin.flush()
        except BrokenPipeError:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"Server process terminated. stderr: {stderr}")

        # Read response
        try:
            response_str = self.process.stdout.readline()
        except Exception as e:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"Failed to read response: {e}. stderr: {stderr}")

        if not response_str:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"No response from server. stderr: {stderr}")

        if self.verbose:
            print(f"\n<<< Received response:")
            print(response_str.strip())

        try:
            response = json.loads(response_str)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON response: {response_str}. Error: {e}")

        if "error" in response:
            error = response["error"]
            raise RuntimeError(
                f"MCP Error {error.get('code', 'unknown')}: {error.get('message', 'Unknown error')}"
            )

        return response.get("result", {})

    def initialize(self) -> Dict:
        """Initialize connection with MCP server."""
        return self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {},
                "resources": {}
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
        return self._send_request("tools/call", {
            "name": name,
            "arguments": arguments
        })

    def list_resources(self) -> List[Dict]:
        """Get list of available resources."""
        result = self._send_request("resources/list")
        return result.get("resources", [])

    def read_resource(self, uri: str) -> Dict:
        """Read a specific resource."""
        return self._send_request("resources/read", {
            "uri": uri
        })

    def list_prompts(self) -> List[Dict]:
        """Get list of available prompts."""
        result = self._send_request("prompts/list")
        return result.get("prompts", [])

    def get_prompt(self, name: str, arguments: Optional[Dict] = None) -> Dict:
        """Get a specific prompt."""
        return self._send_request("prompts/get", {
            "name": name,
            "arguments": arguments or {}
        })

    def close(self):
        """Close connection and terminate server."""
        if self.process:
            if self.verbose:
                print("\nClosing MCP server...")
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if self.verbose:
                    print("Server didn't terminate gracefully, forcing...")
                self.process.kill()
            self.process = None


def main():
    """CLI interface for MCP client."""
    parser = argparse.ArgumentParser(
        description="Python client for Model Context Protocol servers"
    )
    parser.add_argument("command", help="Command to start MCP server")
    parser.add_argument("args", nargs="*", help="Arguments for the command")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Enable verbose logging")
    parser.add_argument("-e", "--env", action="append",
                        help="Environment variables (KEY=VALUE)")
    parser.add_argument("-a", "--action",
                        choices=["list-tools", "list-resources", "list-prompts", "call-tool"],
                        default="list-tools",
                        help="Action to perform")
    parser.add_argument("-t", "--tool", help="Tool name (for call-tool action)")
    parser.add_argument("-p", "--params", help="Tool parameters as JSON string")

    args = parser.parse_args()

    # Parse environment variables
    env = os.environ.copy()
    if args.env:
        for env_var in args.env:
            if "=" in env_var:
                key, value = env_var.split("=", 1)
                env[key] = value

    # Create and start client
    client = MCPClient(
        command=args.command,
        args=args.args,
        env=env,
        verbose=args.verbose
    )

    try:
        client.start()

        # Initialize
        print("Initializing MCP connection...")
        init_result = client.initialize()
        print(f"✓ Connected to: {init_result.get('serverInfo', {}).get('name', 'Unknown')}")
        print(f"  Version: {init_result.get('serverInfo', {}).get('version', 'Unknown')}")

        # Perform requested action
        if args.action == "list-tools":
            print("\nAvailable Tools:")
            tools = client.list_tools()
            if tools:
                for tool in tools:
                    print(f"\n  • {tool.get('name')}")
                    if tool.get('description'):
                        print(f"    {tool.get('description')}")
                    if tool.get('inputSchema'):
                        print(f"    Parameters: {json.dumps(tool.get('inputSchema'), indent=6)}")
            else:
                print("  No tools available")

        elif args.action == "list-resources":
            print("\nAvailable Resources:")
            resources = client.list_resources()
            if resources:
                for resource in resources:
                    print(f"\n  • {resource.get('uri')}")
                    if resource.get('name'):
                        print(f"    Name: {resource.get('name')}")
                    if resource.get('description'):
                        print(f"    {resource.get('description')}")
            else:
                print("  No resources available")

        elif args.action == "list-prompts":
            print("\nAvailable Prompts:")
            prompts = client.list_prompts()
            if prompts:
                for prompt in prompts:
                    print(f"\n  • {prompt.get('name')}")
                    if prompt.get('description'):
                        print(f"    {prompt.get('description')}")
            else:
                print("  No prompts available")

        elif args.action == "call-tool":
            if not args.tool:
                print("Error: --tool parameter required for call-tool action")
                sys.exit(1)

            params = {}
            if args.params:
                try:
                    params = json.loads(args.params)
                except json.JSONDecodeError as e:
                    print(f"Error: Invalid JSON in --params: {e}")
                    sys.exit(1)

            print(f"\nCalling tool: {args.tool}")
            result = client.call_tool(args.tool, params)
            print("\nResult:")
            print(json.dumps(result, indent=2))

    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    main()
