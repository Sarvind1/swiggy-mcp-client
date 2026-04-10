# Swiggy MCP API Client - Usage Guide

Complete guide for using the Swiggy Instamart MCP API client to interact with Swiggy's grocery and order services without authentication tokens.

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Installation](#installation)
3. [Configuration File Format](#configuration-file-format)
4. [Available API Tools](#available-api-tools)
5. [Common Use Cases](#common-use-cases)
6. [Advanced Examples](#advanced-examples)
7. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### Step 1: Create a sample config file
```bash
python3 swiggy_api.py --create-sample
```

### Step 2: Edit `config.json` with your desired API calls

### Step 3: Run the script
```bash
python3 swiggy_api.py config.json
```

Results will be saved in the `output/` directory.

---

## 📦 Installation

### Prerequisites
- Python 3.7+
- Node.js and npm (for `npx`)
- Internet connection

### Install dependencies
```bash
# Install npx if not already installed
npm install -g npx

# No Python dependencies required - uses only standard library!
```

---

## ⚙️ Configuration File Format

The `config.json` file defines which API calls to make:

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Human-readable description of this call",
      "tool": "tool_name",
      "arguments": {
        "param1": "value1",
        "param2": "value2"
      },
      "save_as": "output_filename.json"
    }
  ]
}
```

### Fields Explanation:

- **`server_url`** (optional): Swiggy MCP server URL (default: `https://mcp.swiggy.com/im`)
- **`api_calls`**: Array of API calls to execute in sequence
  - **`description`**: What this API call does (for logging)
  - **`tool`**: Name of the Swiggy API tool to call (see [Available API Tools](#available-api-tools))
  - **`arguments`**: Parameters for the API call
  - **`save_as`** (optional): Filename to save individual result

---

## 🛠️ Available API Tools

### 1. **get_addresses**
Get all saved delivery addresses for your Swiggy account.

**Parameters:** None

**Example:**
```json
{
  "description": "Get all my saved addresses",
  "tool": "get_addresses",
  "arguments": {},
  "save_as": "addresses.json"
}
```

**Response includes:**
- Address ID
- Full address text
- Area, city, state
- Last order date

---

### 2. **search_products**
Search for products available at a specific address.

**Parameters:**
- `addressId` (required): Address ID from `get_addresses`
- `query` (required): Search term (e.g., "milk", "bread", "chips")
- `offset` (optional): Pagination offset (default: 0)

**Example:**
```json
{
  "description": "Search for milk products",
  "tool": "search_products",
  "arguments": {
    "addressId": "12345abc",
    "query": "milk",
    "offset": 0
  },
  "save_as": "milk_products.json"
}
```

**Response includes:**
- Product name, brand, description
- SPIN ID (needed for cart operations)
- Price, MRP, discount
- Variants (different sizes/quantities)
- Images

---

### 3. **get_cart**
Get current cart contents and bill breakdown.

**Parameters:** None

**Example:**
```json
{
  "description": "Get my current cart",
  "tool": "get_cart",
  "arguments": {},
  "save_as": "cart.json"
}
```

**Response includes:**
- Cart items (products, quantities, prices)
- Bill breakdown (subtotal, delivery, discounts, total)
- Delivery address
- Payment method

---

### 4. **update_cart**
Add or update items in the cart (replaces entire cart).

**Parameters:**
- `selectedAddressId` (required): Address ID from `get_addresses`
- `items` (required): Array of items to add
  - `spinId`: Product SPIN ID from `search_products`
  - `quantity`: Number of items

**Example:**
```json
{
  "description": "Add 2 milk cartons and 1 bread to cart",
  "tool": "update_cart",
  "arguments": {
    "selectedAddressId": "12345abc",
    "items": [
      {
        "spinId": "SPIN-123456",
        "quantity": 2
      },
      {
        "spinId": "SPIN-789012",
        "quantity": 1
      }
    ]
  },
  "save_as": "updated_cart.json"
}
```

---

### 5. **clear_cart**
Remove all items from the cart.

**Parameters:** None

**Example:**
```json
{
  "description": "Clear my cart",
  "tool": "clear_cart",
  "arguments": {},
  "save_as": "cart_cleared.json"
}
```

---

### 6. **get_orders**
Get order history from the last 15 days.

**Parameters:**
- `count` (optional): Number of orders to fetch (default: 10, max: 20)
- `orderType` (optional): Order type filter (default: "DASH")
  - "DASH" = Instamart
  - "FOOD" = Food delivery
- `fromTime` (optional): Unix timestamp in milliseconds (fetch orders from this time)
- `activeOnly` (optional): Set to `true` to get only active/ongoing orders

**Example 1: Last 10 orders**
```json
{
  "description": "Get my last 10 orders",
  "tool": "get_orders",
  "arguments": {
    "count": 10,
    "orderType": "DASH"
  },
  "save_as": "orders.json"
}
```

**Example 2: Orders from specific date**
```json
{
  "description": "Get orders since Jan 1, 2024",
  "tool": "get_orders",
  "arguments": {
    "count": 20,
    "orderType": "DASH",
    "fromTime": 1704067200000
  },
  "save_as": "orders_2024.json"
}
```

**Example 3: Active orders only**
```json
{
  "description": "Get my active orders",
  "tool": "get_orders",
  "arguments": {
    "count": 5,
    "activeOnly": true
  },
  "save_as": "active_orders.json"
}
```

**Response includes:**
- Order ID
- Order status (delivered, in-progress, etc.)
- Items ordered
- Total amount
- Delivery address coordinates (lat/lng)
- Order date/time

---

### 7. **track_order**
Real-time tracking for a specific order.

**Parameters:**
- `orderId` (required): Order ID (get from `get_orders`)
- `lat` (required): Delivery address latitude
- `lng` (required): Delivery address longitude

**Example:**
```json
{
  "description": "Track my order 12345",
  "tool": "track_order",
  "arguments": {
    "orderId": "12345",
    "lat": 12.9716,
    "lng": 77.5946
  },
  "save_as": "order_tracking.json"
}
```

**Response includes:**
- Current order status
- ETA (estimated time of arrival)
- Delivery partner location
- Store information
- Order items and payment details

---

### 8. **checkout**
Place an order (⚠️ Use with caution!)

**Parameters:**
- `addressId` (required): Delivery address ID

**Example:**
```json
{
  "description": "Place order to my home address",
  "tool": "checkout",
  "arguments": {
    "addressId": "12345abc"
  },
  "save_as": "order_placed.json"
}
```

**⚠️ Important Notes:**
- Maximum order value: ₹1000 (beta restriction)
- This ACTUALLY places an order - be careful!
- Always use `get_cart` first to verify contents
- Charges will be applied to your linked payment method

---

## 💡 Common Use Cases

### Use Case 1: Get My Order History
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Get last 15 orders",
      "tool": "get_orders",
      "arguments": {
        "count": 15,
        "orderType": "DASH"
      },
      "save_as": "my_orders.json"
    }
  ]
}
```

---

### Use Case 2: Search and Add Product to Cart

**Step 1:** Get addresses
```bash
python3 swiggy_api.py --create-sample
# Edit config.json with just get_addresses
python3 swiggy_api.py config.json
# Check output/addresses.json for your addressId
```

**Step 2:** Search for products
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Search for eggs",
      "tool": "search_products",
      "arguments": {
        "addressId": "YOUR_ADDRESS_ID",
        "query": "eggs"
      },
      "save_as": "eggs_search.json"
    }
  ]
}
```

**Step 3:** Add to cart
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Add 2 egg packs to cart",
      "tool": "update_cart",
      "arguments": {
        "selectedAddressId": "YOUR_ADDRESS_ID",
        "items": [
          {
            "spinId": "SPIN_ID_FROM_SEARCH",
            "quantity": 2
          }
        ]
      },
      "save_as": "cart_updated.json"
    },
    {
      "description": "View updated cart",
      "tool": "get_cart",
      "arguments": {},
      "save_as": "current_cart.json"
    }
  ]
}
```

---

### Use Case 3: Track Active Orders
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Get active orders",
      "tool": "get_orders",
      "arguments": {
        "count": 5,
        "activeOnly": true
      },
      "save_as": "active_orders.json"
    }
  ]
}
```

Then manually check the `active_orders.json` file for order IDs and coordinates, and track specific orders:

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Track order 12345",
      "tool": "track_order",
      "arguments": {
        "orderId": "ORDER_ID_FROM_ACTIVE_ORDERS",
        "lat": 12.9716,
        "lng": 77.5946
      },
      "save_as": "order_12345_tracking.json"
    }
  ]
}
```

---

### Use Case 4: Get Orders from Last Month
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Orders from last 30 days",
      "tool": "get_orders",
      "arguments": {
        "count": 20,
        "orderType": "DASH",
        "fromTime": 1704067200000
      },
      "save_as": "last_month_orders.json"
    }
  ]
}
```

**How to calculate `fromTime`:**
```python
from datetime import datetime, timedelta

# Get timestamp for 30 days ago
thirty_days_ago = datetime.now() - timedelta(days=30)
timestamp_ms = int(thirty_days_ago.timestamp() * 1000)
print(f"fromTime: {timestamp_ms}")
```

Or use an online converter: https://www.epochconverter.com/

---

### Use Case 5: View Cart and Clear It
```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Check current cart",
      "tool": "get_cart",
      "arguments": {},
      "save_as": "cart_before_clear.json"
    },
    {
      "description": "Clear the cart",
      "tool": "clear_cart",
      "arguments": {},
      "save_as": "cart_cleared.json"
    },
    {
      "description": "Verify cart is empty",
      "tool": "get_cart",
      "arguments": {},
      "save_as": "cart_after_clear.json"
    }
  ]
}
```

---

## 🔧 Advanced Examples

### Example 1: Complete Shopping Workflow
This example shows a complete workflow: get addresses → search → add to cart → checkout.

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Step 1: Get my addresses",
      "tool": "get_addresses",
      "arguments": {},
      "save_as": "01_addresses.json"
    },
    {
      "description": "Step 2: Search for milk",
      "tool": "search_products",
      "arguments": {
        "addressId": "YOUR_ADDRESS_ID",
        "query": "milk"
      },
      "save_as": "02_milk_search.json"
    },
    {
      "description": "Step 3: Clear existing cart",
      "tool": "clear_cart",
      "arguments": {},
      "save_as": "03_cart_cleared.json"
    },
    {
      "description": "Step 4: Add milk to cart",
      "tool": "update_cart",
      "arguments": {
        "selectedAddressId": "YOUR_ADDRESS_ID",
        "items": [
          {
            "spinId": "SPIN_ID_FROM_SEARCH",
            "quantity": 1
          }
        ]
      },
      "save_as": "04_cart_updated.json"
    },
    {
      "description": "Step 5: Review cart before checkout",
      "tool": "get_cart",
      "arguments": {},
      "save_as": "05_cart_final.json"
    }
  ]
}
```

⚠️ **Note:** You need to run this in stages - get addresses first, then use the actual IDs in subsequent calls.

---

### Example 2: Order Analysis
Get detailed order history for analysis.

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "All orders from last 15 days",
      "tool": "get_orders",
      "arguments": {
        "count": 20,
        "orderType": "DASH"
      },
      "save_as": "all_orders.json"
    },
    {
      "description": "Only active orders",
      "tool": "get_orders",
      "arguments": {
        "count": 10,
        "activeOnly": true
      },
      "save_as": "active_only.json"
    }
  ]
}
```

Then you can analyze the JSON files to calculate:
- Total spending
- Frequent items
- Average order value
- Delivery patterns

---

### Example 3: Product Search Comparison
Search for the same product at different addresses.

```json
{
  "server_url": "https://mcp.swiggy.com/im",
  "api_calls": [
    {
      "description": "Search eggs at Address 1",
      "tool": "search_products",
      "arguments": {
        "addressId": "ADDRESS_ID_1",
        "query": "eggs"
      },
      "save_as": "eggs_address1.json"
    },
    {
      "description": "Search eggs at Address 2",
      "tool": "search_products",
      "arguments": {
        "addressId": "ADDRESS_ID_2",
        "query": "eggs"
      },
      "save_as": "eggs_address2.json"
    }
  ]
}
```

Compare pricing and availability across locations!

---

## 🐛 Troubleshooting

### Error: "npx: command not found"
**Solution:** Install Node.js and npm
```bash
# macOS
brew install node

# Ubuntu/Debian
sudo apt install nodejs npm

# Windows
# Download from https://nodejs.org/
```

---

### Error: "MCP server not started"
**Solution:** Check internet connection and server URL
```bash
# Test connection manually
npx mcp-remote https://mcp.swiggy.com/im
```

---

### Error: "Invalid JSON in config file"
**Solution:** Validate your JSON syntax
```bash
# Use Python to validate
python3 -m json.tool config.json
```

Common JSON mistakes:
- Missing commas between objects
- Trailing commas after last item
- Unquoted strings
- Single quotes instead of double quotes

---

### Empty or No Results
**Possible causes:**
1. **Wrong addressId**: Make sure you're using a valid address ID from `get_addresses`
2. **Product not available**: Try a different search query
3. **No orders**: Check date range with `fromTime` parameter
4. **Network issues**: Check internet connection

---

### Authentication Issues
The Swiggy MCP server should work without authentication when accessed through `mcp-remote`. If you get auth errors:
1. Make sure you're using the correct server URL
2. Try clearing browser cookies/cache
3. Check if Swiggy's MCP service is available

---

## 📚 Additional Resources

### Date/Time Conversion
Convert dates to Unix timestamps for `fromTime` parameter:

**Python:**
```python
from datetime import datetime

# Convert date to timestamp
date = datetime(2024, 1, 1)
timestamp_ms = int(date.timestamp() * 1000)
print(timestamp_ms)  # 1704067200000
```

**Online converter:**
https://www.epochconverter.com/

---

### Sample Data Structure

**Addresses response:**
```json
{
  "addresses": [
    {
      "id": "abc123",
      "address": "123 Main St, Apartment 4B",
      "area": "Koramangala",
      "city": "Bangalore",
      "lastOrderDate": "2024-01-15"
    }
  ]
}
```

**Search results:**
```json
{
  "products": [
    {
      "name": "Amul Taaza Milk",
      "spinId": "SPIN-123456",
      "price": 27,
      "mrp": 30,
      "quantity": "500 ml",
      "brand": "Amul"
    }
  ]
}
```

**Cart response:**
```json
{
  "items": [
    {
      "name": "Amul Taaza Milk",
      "quantity": 2,
      "price": 54
    }
  ],
  "bill": {
    "subtotal": 54,
    "delivery": 0,
    "total": 54
  }
}
```

---

## 🎯 Tips and Best Practices

1. **Always get addresses first** - You need addressId for most operations
2. **Search before adding to cart** - Get the correct spinId from search results
3. **Use descriptive filenames** - Name your save_as files clearly (e.g., `2024_jan_orders.json`)
4. **Test with get_cart first** - Before checkout, always verify cart contents
5. **Use verbose mode for debugging** - Add `-v` flag to see detailed request/response logs
6. **Sequential calls** - API calls execute in order, so structure your workflow accordingly
7. **Save important results** - Always use `save_as` for data you want to analyze later
8. **Check timestamp limits** - `get_orders` only fetches last 15 days

---

## 🚨 Important Warnings

1. **Checkout is REAL** - The `checkout` tool will actually place an order and charge you!
2. **Beta restrictions** - Order value limited to ₹1000
3. **No undo** - Once an order is placed, you can't cancel via API
4. **Rate limits** - Don't spam API calls, use reasonable delays
5. **Personal data** - Output files contain your addresses and order history - keep them secure

---

## 📞 Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Validate your config file JSON syntax
3. Run with `-v` flag for verbose debugging
4. Check Swiggy's MCP server status

---

## 🎉 Examples Ready to Use

### Get Started Fast:
```bash
# 1. Create sample config
python3 swiggy_api.py --create-sample

# 2. Get your addresses (no changes needed!)
python3 swiggy_api.py config.json

# 3. Check output/addresses.json for your address IDs

# 4. Edit config.json with your address IDs and desired API calls

# 5. Run again!
python3 swiggy_api.py config.json -v
```

Happy shopping! 🛒
