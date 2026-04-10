#!/usr/bin/env python3
"""
MCP Logging Proxy - Intercepts and logs all MCP JSON-RPC communication

Usage:
  1. Save this script
  2. Make it executable: chmod +x mcp_proxy.py
  3. Update your MCP config to use this proxy:
     {
       "mcpServers": {
         "myserver": {
           "command": "python3",
           "args": ["/path/to/mcp_proxy.py", "node", "/path/to/actual/server.js"],
           "env": {"API_KEY": "your-key"}
         }
       }
     }
  4. Restart Claude Desktop
  5. Logs will appear in stderr (usually Claude Desktop's console)

This will capture ALL communication between Claude and the MCP server,
including authentication, requests, and responses.
"""

import subprocess
import sys
import json
from datetime import datetime
import os

# Color codes for terminal output (if supported)
GREEN = '\033[92m'
BLUE = '\033[94m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'
BOLD = '\033[1m'

# Check if colors are supported
USE_COLORS = sys.stderr.isatty() and os.name != 'nt'

def colorize(text, color):
    """Add color to text if supported."""
    if USE_COLORS:
        return f"{color}{text}{RESET}"
    return text

def log_message(direction, message):
    """Log a message with timestamp and pretty formatting."""
    timestamp = datetime.now().isoformat()

    if direction.startswith(">>>"):
        color = GREEN
    else:
        color = BLUE

    print(f"\n{colorize(f'[{timestamp}] {direction}', BOLD + color)}", file=sys.stderr)
    print(colorize("=" * 80, color), file=sys.stderr)

    try:
        # Try to pretty-print JSON
        data = json.loads(message)
        formatted = json.dumps(data, indent=2)

        # Highlight specific fields
        if "method" in data:
            method = data["method"]
            print(colorize(f"Method: {method}", YELLOW), file=sys.stderr)

        if "params" in data and "name" in data.get("params", {}):
            tool_name = data["params"]["name"]
            print(colorize(f"Tool: {tool_name}", YELLOW), file=sys.stderr)

        print(formatted, file=sys.stderr)

        # Warn about potential secrets
        json_str = json.dumps(data).lower()
        if any(word in json_str for word in ['token', 'key', 'secret', 'password', 'auth']):
            print(colorize("\n⚠️  WARNING: This message may contain authentication secrets!", RED + BOLD), file=sys.stderr)
    except json.JSONDecodeError:
        # If not JSON, print as-is
        print(message, file=sys.stderr)
    except Exception as e:
        print(f"Error formatting message: {e}", file=sys.stderr)
        print(message, file=sys.stderr)

    print(colorize("=" * 80, color), file=sys.stderr)
    sys.stderr.flush()

def log_env_vars():
    """Log environment variables being passed to the server."""
    print(colorize("\n" + "=" * 80, YELLOW), file=sys.stderr)
    print(colorize("ENVIRONMENT VARIABLES", BOLD + YELLOW), file=sys.stderr)
    print(colorize("=" * 80, YELLOW), file=sys.stderr)

    # List potentially interesting environment variables
    interesting_vars = [
        'API_KEY', 'AUTH_TOKEN', 'ACCESS_TOKEN', 'CLIENT_ID',
        'CLIENT_SECRET', 'OAUTH_TOKEN', 'SWIGGY_AUTH_TOKEN',
        'SWIGGY_DEVICE_ID', 'AUTH', 'TOKEN', 'SECRET'
    ]

    found_any = False
    for key, value in os.environ.items():
        # Check if the key matches any interesting patterns
        if any(pattern in key.upper() for pattern in interesting_vars):
            # Mask the value for security
            if len(value) > 10:
                masked = value[:4] + "*" * (len(value) - 8) + value[-4:]
            else:
                masked = "*" * len(value)
            print(f"{key} = {masked}", file=sys.stderr)
            found_any = True

    if not found_any:
        print("No authentication-related environment variables found.", file=sys.stderr)

    print(colorize("=" * 80 + "\n", YELLOW), file=sys.stderr)
    sys.stderr.flush()

def main():
    """Run the actual MCP server and log all communication."""
    if len(sys.argv) < 2:
        print("MCP Logging Proxy", file=sys.stderr)
        print("Usage: mcp_proxy.py <command> [args...]", file=sys.stderr)
        print("\nExample:", file=sys.stderr)
        print("  mcp_proxy.py node /path/to/server/index.js", file=sys.stderr)
        sys.exit(1)

    # Log startup information
    print(colorize("\n" + "=" * 80, BOLD + YELLOW), file=sys.stderr)
    print(colorize("MCP LOGGING PROXY STARTED", BOLD + YELLOW), file=sys.stderr)
    print(colorize("=" * 80, YELLOW), file=sys.stderr)
    print(f"Proxying to: {' '.join(sys.argv[1:])}", file=sys.stderr)
    print(colorize("=" * 80 + "\n", YELLOW), file=sys.stderr)
    sys.stderr.flush()

    # Log environment variables
    log_env_vars()

    # Start the actual MCP server
    try:
        process = subprocess.Popen(
            sys.argv[1:],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=sys.stderr,
            text=True,
            bufsize=1
        )
    except FileNotFoundError:
        print(colorize(f"\n❌ ERROR: Command not found: {sys.argv[1]}", RED + BOLD), file=sys.stderr)
        print(f"\nMake sure '{sys.argv[1]}' is installed and in your PATH.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(colorize(f"\n❌ ERROR: Failed to start server: {e}", RED + BOLD), file=sys.stderr)
        sys.exit(1)

    message_count = 0

    try:
        while True:
            # Read from our stdin (Claude Desktop -> Proxy)
            line = sys.stdin.readline()
            if not line:
                break

            message_count += 1
            log_message(f">>> MESSAGE #{message_count} TO SERVER", line.strip())

            # Forward to actual server (Proxy -> MCP Server)
            try:
                process.stdin.write(line)
                process.stdin.flush()
            except BrokenPipeError:
                print(colorize("\n❌ ERROR: Server process terminated unexpectedly", RED + BOLD), file=sys.stderr)
                break

            # Read response from server (MCP Server -> Proxy)
            response = process.stdout.readline()
            if not response:
                print(colorize("\n⚠️  WARNING: No response from server", YELLOW), file=sys.stderr)
                break

            log_message(f"<<< MESSAGE #{message_count} FROM SERVER", response.strip())

            # Forward to our stdout (Proxy -> Claude Desktop)
            sys.stdout.write(response)
            sys.stdout.flush()

    except KeyboardInterrupt:
        print(colorize("\n\n⚠️  Proxy interrupted by user", YELLOW), file=sys.stderr)
    except Exception as e:
        print(colorize(f"\n❌ ERROR: {e}", RED + BOLD), file=sys.stderr)
    finally:
        print(colorize(f"\n\nTotal messages exchanged: {message_count}", BOLD), file=sys.stderr)
        print(colorize("Shutting down MCP server...", YELLOW), file=sys.stderr)
        process.terminate()
        try:
            process.wait(timeout=5)
            print(colorize("✓ Server shut down gracefully", GREEN), file=sys.stderr)
        except subprocess.TimeoutExpired:
            print(colorize("⚠️  Server didn't terminate, forcing shutdown...", YELLOW), file=sys.stderr)
            process.kill()
            process.wait()
            print(colorize("✓ Server killed", GREEN), file=sys.stderr)

if __name__ == "__main__":
    main()
