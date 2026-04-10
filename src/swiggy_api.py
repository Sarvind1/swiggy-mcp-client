#!/usr/bin/env python3
"""
Swiggy MCP API Client - Execute Swiggy API calls from a JSON configuration file
"""

import subprocess
import json
import sys
import os
from datetime import datetime
from typing import Dict, List, Any, Optional


class SwiggyMCPClient:
    """Client for interacting with Swiggy Instamart MCP server."""

    def __init__(self, server_url: str = "https://mcp.swiggy.com/im", verbose: bool = False):
        """
        Initialize Swiggy MCP client.

        Args:
            server_url: Swiggy MCP server URL
            verbose: Enable verbose logging
        """
        self.server_url = server_url
        self.verbose = verbose
        self.process = None
        self.request_id = 0

    def start(self):
        """Start the MCP server connection."""
        if self.verbose:
            print(f"🔌 Connecting to Swiggy MCP server: {self.server_url}")

        self.process = subprocess.Popen(
            ["npx", "mcp-remote", self.server_url],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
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
            print(f"\n📤 Sending request: {method}")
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
            print(f"\n📥 Received response:")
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
                "name": "swiggy-api-client",
                "version": "1.0.0"
            }
        })

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on the Swiggy MCP server."""
        return self._send_request("tools/call", {
            "name": name,
            "arguments": arguments
        })

    def close(self):
        """Close connection and terminate server."""
        if self.process:
            if self.verbose:
                print("\n🔌 Closing Swiggy MCP connection...")
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if self.verbose:
                    print("⚠️  Server didn't terminate gracefully, forcing...")
                self.process.kill()
            self.process = None


def execute_api_calls(config_path: str, output_dir: str = "output", verbose: bool = False):
    """
    Execute API calls from a JSON configuration file.

    Args:
        config_path: Path to the JSON config file
        output_dir: Directory to save output files
        verbose: Enable verbose logging
    """
    # Load configuration
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: Config file not found: {config_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in config file: {e}")
        sys.exit(1)

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Extract configuration
    server_url = config.get("server_url", "https://mcp.swiggy.com/im")
    api_calls = config.get("api_calls", [])

    if not api_calls:
        print("⚠️  Warning: No API calls found in config file")
        return

    # Initialize client
    client = SwiggyMCPClient(server_url=server_url, verbose=verbose)

    # Store results
    results = {
        "timestamp": datetime.now().isoformat(),
        "server_url": server_url,
        "results": []
    }

    try:
        # Start connection
        client.start()

        # Initialize
        print("🚀 Initializing connection to Swiggy MCP server...")
        init_result = client.initialize()
        server_name = init_result.get('serverInfo', {}).get('name', 'Unknown')
        server_version = init_result.get('serverInfo', {}).get('version', 'Unknown')
        print(f"✅ Connected to: {server_name} v{server_version}\n")

        # Execute each API call
        for i, call in enumerate(api_calls, 1):
            tool_name = call.get("tool")
            arguments = call.get("arguments", {})
            description = call.get("description", f"Call {i}")
            save_as = call.get("save_as")

            if not tool_name:
                print(f"⚠️  Skipping call {i}: No tool name specified")
                continue

            print(f"📞 [{i}/{len(api_calls)}] {description}")
            print(f"   Tool: {tool_name}")
            if arguments:
                print(f"   Arguments: {json.dumps(arguments, indent=15)[2:]}")

            try:
                result = client.call_tool(tool_name, arguments)

                # Store result
                call_result = {
                    "call_number": i,
                    "description": description,
                    "tool": tool_name,
                    "arguments": arguments,
                    "status": "success",
                    "result": result
                }
                results["results"].append(call_result)

                # Save individual result if specified
                if save_as:
                    output_path = os.path.join(output_dir, save_as)
                    with open(output_path, 'w') as f:
                        json.dump(result, f, indent=2)
                    print(f"   💾 Saved to: {output_path}")

                print(f"   ✅ Success\n")

            except Exception as e:
                print(f"   ❌ Error: {e}\n")
                call_result = {
                    "call_number": i,
                    "description": description,
                    "tool": tool_name,
                    "arguments": arguments,
                    "status": "error",
                    "error": str(e)
                }
                results["results"].append(call_result)

        # Save complete results
        results_path = os.path.join(output_dir, "all_results.json")
        with open(results_path, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"📊 Summary:")
        print(f"   Total calls: {len(api_calls)}")
        print(f"   Successful: {sum(1 for r in results['results'] if r['status'] == 'success')}")
        print(f"   Failed: {sum(1 for r in results['results'] if r['status'] == 'error')}")
        print(f"   Complete results saved to: {results_path}")

    except Exception as e:
        print(f"\n❌ Fatal error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


def main():
    """CLI interface."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Execute Swiggy API calls from a JSON configuration file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Execute calls from config.json
  python3 swiggy_api.py config.json

  # Execute with verbose output
  python3 swiggy_api.py config.json -v

  # Execute and save to custom output directory
  python3 swiggy_api.py config.json -o my_results

  # Create a sample config file
  python3 swiggy_api.py --create-sample
        """
    )

    parser.add_argument("config", nargs="?", help="Path to JSON config file")
    parser.add_argument("-o", "--output", default="output",
                        help="Output directory for results (default: output)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Enable verbose logging")
    parser.add_argument("--create-sample", action="store_true",
                        help="Create a sample config.json file")

    args = parser.parse_args()

    if args.create_sample:
        sample_config = {
            "server_url": "https://mcp.swiggy.com/im",
            "api_calls": [
                {
                    "description": "Get saved addresses",
                    "tool": "get_addresses",
                    "arguments": {},
                    "save_as": "addresses.json"
                },
                {
                    "description": "Get current cart",
                    "tool": "get_cart",
                    "arguments": {},
                    "save_as": "cart.json"
                },
                {
                    "description": "Get order history (last 10 orders)",
                    "tool": "get_orders",
                    "arguments": {
                        "count": 10,
                        "orderType": "DASH"
                    },
                    "save_as": "orders.json"
                }
            ]
        }

        with open("config.json", 'w') as f:
            json.dump(sample_config, f, indent=2)

        print("✅ Created sample config.json file")
        print("   Edit the file to customize your API calls")
        sys.exit(0)

    if not args.config:
        parser.print_help()
        sys.exit(1)

    execute_api_calls(args.config, args.output, args.verbose)


if __name__ == "__main__":
    main()
