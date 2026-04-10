# Swiggy MCP API Client

Python client to interact with Swiggy Instamart's Model Context Protocol (MCP) server without requiring API tokens.

## Features

- ✅ Access Swiggy Instamart API without authentication tokens
- ✅ Fetch order history with date range filters
- ✅ Search products and get current prices
- ✅ View and manage cart
- ✅ Generate Excel reports with order analysis
- ✅ Track orders in real-time

## Quick Start

```bash
# Install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run order analysis
python3 src/order_analysis.py -d 2024-11-29

# Or use the general API client
python3 src/swiggy_api.py examples/config_template.json
```

## Project Structure

```
.
├── src/                    # Source code
│   ├── order_analysis.py   # Order history analysis with Excel export
│   └── swiggy_api.py       # General-purpose API client
├── examples/               # Example configuration files
│   └── config_template.json
├── docs/                   # Documentation and guides
│   ├── mcp_client.py       # Standalone MCP client
│   ├── mcp_proxy.py        # MCP proxy for debugging
│   ├── mcp_config_guide.md
│   └── capture_mcp_config.md
├── output/                 # Generated output files
│   ├── order_history_final.xlsx
│   ├── orders_raw.json
│   └── prices_cache.json
├── archive/                # Old test files
├── USAGE_GUIDE.md          # Detailed usage guide
└── requirements.txt
```

## Main Tools

### 1. Order Analysis (`order_analysis.py`)

Generate Excel reports with order history and current product prices.

```bash
# Basic usage
python3 src/order_analysis.py -d 2024-11-29

# Options
python3 src/order_analysis.py \
  -d 2024-11-29 \        # Start date
  -c 20 \                # Max orders (default: 20)
  -o my_report.xlsx \    # Output filename
  --save-json \          # Save raw JSON data
  -v                     # Verbose mode
```

**Output:** Excel with 2 tabs:
- **Tab 1:** Order summary (date, order ID, amount, address, status)
- **Tab 2:** Order items with current prices (MRP, offer price, discount)

### 2. General API Client (`swiggy_api.py`)

Execute any Swiggy MCP API calls from a JSON config file.

```bash
# Create sample config
python3 src/swiggy_api.py --create-sample

# Run API calls
python3 src/swiggy_api.py config.json -v
```

## Available API Tools

- **get_addresses** - Get saved delivery addresses
- **search_products** - Search for products
- **get_cart** - View cart contents
- **update_cart** - Add/modify cart items
- **clear_cart** - Empty cart
- **get_orders** - Order history (last 15 days)
- **track_order** - Real-time order tracking
- **checkout** - Place order (⚠️ charges real money!)

## Configuration Example

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Get my last 10 orders",
      "tool": "get_orders",
      "arguments": {
        "count": 10,
        "orderType": "DASH"
      },
      "save_as": "my_orders.json"
    }
  ]
}
```

## Key Notes

- **No authentication required** - Server is publicly accessible
- **Current prices** - Prices are fetched from current catalog, not historical
- **SKU mismatch** - Historical order `itemId` ≠ current catalog `spinId`
- **Name matching** - Products matched by name (65-80% match rate typical)
- **Discontinued items** - Show as "N/A" in price columns

## Documentation

- [**USAGE_GUIDE.md**](USAGE_GUIDE.md) - Comprehensive guide with examples
- [**docs/mcp_config_guide.md**](docs/mcp_config_guide.md) - MCP protocol details
- [**docs/capture_mcp_config.md**](docs/capture_mcp_config.md) - How to capture MCP traffic

## Example Output

**Order Analysis:**
- 19 orders analyzed
- 120 unique products identified
- 78/120 (65%) products matched and priced
- Excel report with order summary and item-level pricing

**API Efficiency:**
- 121 total API calls (1 for orders + 120 for unique product prices)
- ~1-2 minutes runtime

## Requirements

- Python 3.7+
- Node.js and npm (for `npx mcp-remote`)
- Internet connection

## License

This is a research/educational tool for interacting with Swiggy's public MCP server.

## Disclaimer

⚠️ **Use responsibly:**
- The `checkout` tool will actually place orders
- Order value limited to ₹1000 (beta restriction)
- Personal data in output files - keep them secure
