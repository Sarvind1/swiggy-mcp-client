# How to Capture Live MCP Configuration

This guide shows you how to capture actual MCP network requests to see the exact endpoints, authentication, and request formats.

## Method 1: Find Your MCP Configuration File

### Step 1: Locate the Configuration
The MCP configuration is typically stored in Claude Desktop's settings:

**macOS:**
```bash
# Check for MCP settings
ls -la ~/Library/Application\ Support/Claude/
cat ~/Library/Application\ Support/Claude/mcp_settings.json

# Also check
cat ~/.claude/config.json
```

**Linux:**
```bash
# Check for MCP settings
ls -la ~/.config/Claude/
cat ~/.config/Claude/mcp_settings.json

# Also check
cat ~/.claude/config.json
```

**Windows (PowerShell):**
```powershell
# Check for MCP settings
Get-ChildItem $env:APPDATA\Claude\
Get-Content $env:APPDATA\Claude\mcp_settings.json

# Also check
Get-Content $env:USERPROFILE\.claude\config.json
```

### Step 2: Parse the Configuration
The configuration file typically looks like this:

```json
{
  "mcpServers": {
    "swiggy": {
      "command": "node",
      "args": ["/path/to/swiggy-mcp-server/build/index.js"],
      "env": {
        "AUTH_TOKEN": "your-auth-token-here"
      }
    },
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/directory"]
    }
  }
}
```

## Method 2: Monitor Process Execution

### On macOS/Linux
```bash
# Find running MCP server processes
ps aux | grep -i mcp
ps aux | grep node | grep -v grep

# Monitor a specific process
# Replace <PID> with the actual process ID
sudo strace -p <PID> -e trace=read,write -s 1000

# Or use lsof to see file descriptors
lsof -p <PID>

# Monitor all subprocess launches
sudo dtrace -n 'proc:::exec-success { printf("%s", curpsinfo->pr_psargs); }'
```

### On Windows (PowerShell as Admin)
```powershell
# Find Claude-related processes
Get-Process | Where-Object {$_.ProcessName -like "*Claude*" -or $_.ProcessName -like "*node*"}

# View process command lines
Get-WmiObject Win32_Process | Where-Object {$_.Name -eq "node.exe"} | Select CommandLine

# Use Process Monitor (Procmon) for detailed monitoring
# Download from: https://docs.microsoft.com/en-us/sysinternals/downloads/procmon
```

## Method 3: Use Claude in Chrome DevTools

### Step 1: Enable the Extension
1. Make sure **Claude in Chrome** extension is installed and connected
2. Restart Chrome completely
3. Restart Claude Desktop

### Step 2: Open DevTools
1. Open Chrome
2. Press **F12** or **Ctrl+Shift+I** (Windows/Linux) or **Cmd+Option+I** (Mac)
3. Go to the **Network** tab
4. Enable "Preserve log" checkbox
5. Clear existing logs

### Step 3: Trigger MCP Action
In Claude Desktop (connected to Chrome), trigger an MCP action:
- "Search for products on Swiggy" (if Swiggy MCP is enabled)
- "List my orders"
- Any action that uses an MCP tool

### Step 4: Capture the Request
Look in DevTools Network tab for:
- **WebSocket connections** (WS filter)
- **Fetch/XHR requests**
- Requests to localhost or MCP endpoints

Click on a request to see:
- **Headers** tab: Authentication, Content-Type
- **Payload** tab: Request body (JSON-RPC format)
- **Response** tab: Server response
- **Timing** tab: Connection details

### Example Captured Request
```json
{
  "jsonrpc": "2.0",
  "id": 42,
  "method": "tools/call",
  "params": {
    "name": "search_products",
    "arguments": {
      "query": "milk",
      "addressId": "12345"
    }
  }
}
```

### Example Headers
```
Content-Type: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

## Method 4: Create a Logging Proxy

### Create a proxy script to intercept MCP communication:

```python
#!/usr/bin/env python3
"""
MCP Logging Proxy - Intercepts and logs MCP communication
"""

import subprocess
import sys
import json
from datetime import datetime

def log_message(direction, message):
    """Log a message with timestamp."""
    timestamp = datetime.now().isoformat()
    print(f"\n[{timestamp}] {direction}", file=sys.stderr)
    print("-" * 80, file=sys.stderr)
    try:
        # Try to pretty-print JSON
        data = json.loads(message)
        print(json.dumps(data, indent=2), file=sys.stderr)
    except:
        # If not JSON, print as-is
        print(message, file=sys.stderr)
    print("-" * 80, file=sys.stderr)
    sys.stderr.flush()

def main():
    """Run the actual MCP server and log all communication."""
    if len(sys.argv) < 2:
        print("Usage: mcp_proxy.py <command> [args...]", file=sys.stderr)
        sys.exit(1)

    # Start the actual MCP server
    process = subprocess.Popen(
        sys.argv[1:],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        text=True,
        bufsize=1
    )

    try:
        while True:
            # Read from our stdin (Claude Desktop)
            line = sys.stdin.readline()
            if not line:
                break

            log_message(">>> TO SERVER", line.strip())

            # Forward to actual server
            process.stdin.write(line)
            process.stdin.flush()

            # Read response from server
            response = process.stdout.readline()
            if not response:
                break

            log_message("<<< FROM SERVER", response.strip())

            # Forward to our stdout (Claude Desktop)
            sys.stdout.write(response)
            sys.stdout.flush()

    except KeyboardInterrupt:
        pass
    finally:
        process.terminate()
        process.wait()

if __name__ == "__main__":
    main()
```

### Usage:
1. Save as `mcp_proxy.py`
2. Make executable: `chmod +x mcp_proxy.py`
3. Modify your MCP config to use the proxy:

```json
{
  "mcpServers": {
    "myserver": {
      "command": "python3",
      "args": ["/path/to/mcp_proxy.py", "node", "/path/to/actual/server.js"],
      "env": {
        "API_KEY": "your-key"
      }
    }
  }
}
```

4. Restart Claude Desktop
5. Check logs: Logs will appear in Claude Desktop's console/terminal

## Method 5: Check Environment Variables

MCP servers often receive configuration via environment variables:

```bash
# On macOS/Linux - Check what Claude Desktop passes to MCP servers
ps eww $(pgrep -f "mcp-server")

# Or for a specific process
sudo cat /proc/<PID>/environ | tr '\0' '\n'
```

Look for environment variables like:
- `AUTH_TOKEN`
- `API_KEY`
- `CLIENT_ID`
- `CLIENT_SECRET`
- `OAUTH_TOKEN`
- `ACCESS_TOKEN`

## Method 6: Network Packet Capture

For HTTP-based MCP servers:

```bash
# On macOS/Linux using tcpdump
sudo tcpdump -i any -A -s 0 'tcp port 3000' | tee mcp_capture.log

# Using Wireshark
# 1. Install Wireshark
# 2. Start capture on loopback interface (lo0 or lo)
# 3. Filter: tcp.port == 3000 or tcp.port == 8080
# 4. Trigger MCP action
# 5. Right-click packet -> Follow TCP Stream
```

## What to Look For

When you capture MCP traffic, document:

1. **Connection Type:**
   - Stdio (stdin/stdout)
   - HTTP/HTTPS
   - WebSocket

2. **Authentication:**
   - Bearer tokens
   - API keys
   - OAuth tokens
   - Custom headers

3. **Request Format:**
   ```json
   {
     "jsonrpc": "2.0",
     "id": <number>,
     "method": "<method_name>",
     "params": { ... }
   }
   ```

4. **Common Methods:**
   - `initialize`
   - `tools/list`
   - `tools/call`
   - `resources/list`
   - `resources/read`
   - `prompts/list`
   - `prompts/get`

5. **Response Format:**
   ```json
   {
     "jsonrpc": "2.0",
     "id": <number>,
     "result": { ... }
   }
   ```

6. **Error Format:**
   ```json
   {
     "jsonrpc": "2.0",
     "id": <number>,
     "error": {
       "code": -32000,
       "message": "Error message"
     }
   }
   ```

## Example: Swiggy MCP Configuration

Based on the available Swiggy MCP tools, here's what the configuration might look like:

```json
{
  "mcpServers": {
    "swiggy": {
      "command": "node",
      "args": ["/path/to/swiggy-mcp-server/build/index.js"],
      "env": {
        "SWIGGY_AUTH_TOKEN": "your-swiggy-auth-token",
        "SWIGGY_DEVICE_ID": "your-device-id"
      }
    }
  }
}
```

The server likely communicates via:
- **Protocol:** stdio (JSON-RPC over stdin/stdout)
- **Authentication:** Passed via environment variables
- **API Calls:** The MCP server acts as a proxy to Swiggy's actual API

## Security Note

**⚠️ Warning:** MCP configuration files and network captures may contain sensitive authentication tokens. Always:
- Keep configuration files secure
- Never commit tokens to version control
- Rotate tokens if exposed
- Use environment variables for secrets
- Be careful when sharing logs or captures

## Troubleshooting

### Server Not Starting
```bash
# Check if the command is valid
which node
which npx
which python3

# Try running the server manually
node /path/to/server/index.js

# Check for missing dependencies
cd /path/to/server && npm install
```

### No Response from Server
```bash
# Check server stderr for errors
# Redirect stderr to a file in your proxy script
# Or check Claude Desktop's console logs
```

### Authentication Failing
```bash
# Verify environment variables are set
printenv | grep -i auth
printenv | grep -i token
printenv | grep -i key

# Test with hardcoded values first
# Then move to environment variables
```

## Next Steps

After capturing the MCP configuration:
1. Document the exact command and arguments
2. Note all environment variables and their purposes
3. Test with the Python client (`mcp_client.py`)
4. Implement error handling for your specific use case
5. Consider security implications of storing credentials
