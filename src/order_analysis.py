#!/usr/bin/env python3
"""
Order History Analysis - Fetch Swiggy orders and generate Excel report with pricing
"""

import subprocess
import json
import sys
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


class SwiggyOrderAnalyzer:
    """Analyzer for Swiggy order history with pricing lookup."""

    def __init__(self, server_url: str = "https://mcp.swiggy.com/im", verbose: bool = False):
        self.server_url = server_url
        self.verbose = verbose
        self.process = None
        self.request_id = 0

    def start(self):
        """Start the MCP server connection."""
        if self.verbose:
            print(f"🔌 Connecting to Swiggy MCP server...")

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
            print(f"📤 {method}")

        request_str = json.dumps(request) + "\n"
        try:
            self.process.stdin.write(request_str)
            self.process.stdin.flush()
        except BrokenPipeError:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"Server process terminated. stderr: {stderr}")

        try:
            response_str = self.process.stdout.readline()
        except Exception as e:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"Failed to read response: {e}. stderr: {stderr}")

        if not response_str:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise RuntimeError(f"No response from server. stderr: {stderr}")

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
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "order-analyzer", "version": "1.0.0"}
        })

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on the MCP server."""
        return self._send_request("tools/call", {"name": name, "arguments": arguments})

    def close(self):
        """Close connection."""
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None


def fetch_orders(client: SwiggyOrderAnalyzer, from_timestamp: int, count: int = 20) -> List[Dict]:
    """Fetch orders from specified date."""
    print(f"\n📦 Fetching orders since {datetime.fromtimestamp(from_timestamp/1000).strftime('%Y-%m-%d')}...")

    result = client.call_tool("get_orders", {
        "count": count,
        "orderType": "DASH",
        "fromTime": from_timestamp
    })

    # Parse nested response
    if isinstance(result, dict) and "content" in result:
        content = result["content"][0]["text"]
        data = json.loads(content)
        orders = data.get("data", {}).get("orders", [])
    else:
        orders = result.get("data", {}).get("orders", [])

    print(f"✅ Found {len(orders)} orders")
    return orders


def find_most_used_address(orders: List[Dict]) -> tuple:
    """Find address with most orders."""
    address_counter = Counter()
    address_map = {}

    for order in orders:
        addr_id = order.get("deliveryAddress", {}).get("id")
        if addr_id:
            address_counter[addr_id] += 1
            if addr_id not in address_map:
                address_map[addr_id] = order.get("deliveryAddress", {}).get("addressLine", "Unknown")

    if not address_counter:
        raise ValueError("No valid addresses found in orders")

    most_used_id = address_counter.most_common(1)[0][0]
    most_used_address = address_map[most_used_id]
    order_count = address_counter[most_used_id]

    print(f"\n📍 Most used address ({order_count} orders):")
    print(f"   {most_used_address}")

    return most_used_id, most_used_address


def extract_unique_skus(orders: List[Dict]) -> Dict[str, str]:
    """Extract unique SKU IDs and names from orders."""
    skus = {}
    for order in orders:
        for item in order.get("items", []):
            item_id = item.get("itemId")
            item_name = item.get("name")
            if item_id and item_id not in skus:
                skus[item_id] = item_name

    print(f"\n🔍 Found {len(skus)} unique products across all orders")
    return skus


def fetch_prices(client: SwiggyOrderAnalyzer, skus: Dict[str, str], address_id: str) -> Dict[str, Dict]:
    """Fetch current prices for all unique SKUs."""
    print(f"\n💰 Fetching current prices for {len(skus)} products...")
    prices = {}

    for i, (sku_id, sku_name) in enumerate(skus.items(), 1):
        try:
            if i % 10 == 0:
                print(f"   Progress: {i}/{len(skus)}")

            # Search by product name
            result = client.call_tool("search_products", {
                "addressId": address_id,
                "query": sku_name,
                "offset": 0
            })

            # Parse MCP response - structure is always: result.content[0].text (JSON string)
            content_text = result["content"][0]["text"]
            data = json.loads(content_text)
            products = data["data"]["products"]

            # Match by product name (case-insensitive) - use first matching product's first variation
            # Note: itemId from orders != spinId from search (different SKU systems)
            matched_variation = None
            for product in products:
                if product["displayName"].lower() == sku_name.lower():
                    if product["variations"]:
                        matched_variation = product["variations"][0]  # Use first variation
                        break

            # If found, extract price
            if matched_variation:
                price_info = matched_variation["price"]
                mrp = price_info["mrp"]
                offer_price = price_info["offerPrice"]

                prices[sku_id] = {
                    "name": matched_variation["displayName"],
                    "mrp": mrp,
                    "price": offer_price,
                    "discount": round((1 - offer_price / mrp) * 100, 1) if mrp > 0 else 0,
                    "available": matched_variation["isInStockAndAvailable"]
                }
            else:
                # Not found - mark as unavailable
                prices[sku_id] = {
                    "name": sku_name,
                    "mrp": 0,
                    "price": 0,
                    "discount": 0,
                    "available": False
                }

        except Exception as e:
            if client.verbose:
                print(f"   ⚠️  Error fetching price for {sku_name}: {e}")
            prices[sku_id] = {
                "name": sku_name,
                "mrp": 0,
                "price": 0,
                "discount": 0,
                "available": False
            }

    available_count = sum(1 for p in prices.values() if p["available"])
    print(f"✅ Retrieved prices: {available_count}/{len(skus)} available")

    return prices


def generate_excel(orders: List[Dict], prices: Dict[str, Dict], output_path: str, address_line: str):
    """Generate Excel report with two tabs."""
    print(f"\n📊 Generating Excel report...")

    wb = Workbook()

    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])

    # Tab 1: Order Summary
    ws1 = wb.create_sheet("Order Summary")

    # Headers
    headers1 = ["Order Date", "Order ID", "Total Amount (₹)", "Items Count", "Delivery Address", "Status", "Payment Method"]
    ws1.append(headers1)

    # Style headers
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for col in range(1, len(headers1) + 1):
        cell = ws1.cell(1, col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for order in orders:
        order_date = datetime.fromisoformat(order["createdAt"].replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
        ws1.append([
            order_date,
            order["orderId"],
            order["totalAmount"],
            order["itemCount"],
            order["deliveryAddress"]["addressLine"],
            order["status"],
            order.get("paymentMethod", "N/A")
        ])

    # Auto-size columns
    for col in range(1, len(headers1) + 1):
        ws1.column_dimensions[get_column_letter(col)].width = 20

    # Tab 2: Order Items with Pricing
    ws2 = wb.create_sheet("Order Items with Prices")

    # Headers
    headers2 = ["Order Date", "Order ID", "Product Name", "SKU/Item ID", "Quantity", "Current MRP (₹)", "Current Price (₹)", "Discount %"]
    ws2.append(headers2)

    # Style headers
    for col in range(1, len(headers2) + 1):
        cell = ws2.cell(1, col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for order in orders:
        order_date = datetime.fromisoformat(order["createdAt"].replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
        order_id = order["orderId"]

        for item in order.get("items", []):
            item_id = item.get("itemId")
            item_name = item.get("name")
            quantity = item.get("quantity", 1)

            price_info = prices.get(item_id, {
                "name": item_name,
                "mrp": 0,
                "price": 0,
                "discount": 0,
                "available": False
            })

            # Mark unavailable items
            mrp = price_info["mrp"] if price_info["available"] else "N/A"
            price = price_info["price"] if price_info["available"] else "N/A"
            discount = f"{price_info['discount']}%" if price_info["available"] else "N/A"

            ws2.append([
                order_date,
                order_id,
                item_name,
                item_id,
                quantity,
                mrp,
                price,
                discount
            ])

    # Auto-size columns
    for col in range(1, len(headers2) + 1):
        ws2.column_dimensions[get_column_letter(col)].width = 20

    # Add note at the top of Tab 2
    ws2.insert_rows(1)
    note = f"Note: Prices are CURRENT as of {datetime.now().strftime('%Y-%m-%d %H:%M')}. Prices fetched from: {address_line}"
    ws2.cell(1, 1, note)
    ws2.cell(1, 1).font = Font(italic=True, color="FF0000")
    ws2.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers2))

    # Save
    wb.save(output_path)
    print(f"✅ Excel saved: {output_path}")


def main():
    """Main execution."""
    import argparse

    parser = argparse.ArgumentParser(description="Analyze Swiggy order history and generate Excel report")
    parser.add_argument("-d", "--date", default="2024-11-29", help="Start date (YYYY-MM-DD, default: 2024-11-29)")
    parser.add_argument("-c", "--count", type=int, default=20, help="Max orders to fetch (default: 20)")
    parser.add_argument("-o", "--output", default="order_history.xlsx", help="Output Excel file")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    parser.add_argument("--save-json", action="store_true", help="Save raw JSON data")

    args = parser.parse_args()

    # Parse date to timestamp
    try:
        dt = datetime.strptime(args.date, "%Y-%m-%d")
        from_timestamp = int(dt.timestamp() * 1000)
    except ValueError:
        print(f"❌ Invalid date format: {args.date}. Use YYYY-MM-DD")
        sys.exit(1)

    # Initialize client
    client = SwiggyOrderAnalyzer(verbose=args.verbose)

    try:
        # Connect
        print("🚀 Starting order analysis...")
        client.start()
        client.initialize()

        # Fetch orders
        orders = fetch_orders(client, from_timestamp, args.count)

        if not orders:
            print("⚠️  No orders found for the specified date range")
            sys.exit(0)

        # Save raw orders if requested
        if args.save_json:
            with open("orders_raw.json", "w") as f:
                json.dump(orders, f, indent=2)
            print("💾 Raw orders saved: orders_raw.json")

        # Find most used address
        address_id, address_line = find_most_used_address(orders)

        # Extract unique SKUs
        skus = extract_unique_skus(orders)

        # Fetch prices
        prices = fetch_prices(client, skus, address_id)

        # Save price cache if requested
        if args.save_json:
            with open("prices_cache.json", "w") as f:
                json.dump(prices, f, indent=2)
            print("💾 Price cache saved: prices_cache.json")

        # Generate Excel
        generate_excel(orders, prices, args.output, address_line)

        print(f"\n🎉 Analysis complete!")
        print(f"   Orders analyzed: {len(orders)}")
        print(f"   Unique products: {len(skus)}")
        print(f"   Excel report: {args.output}")

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    main()
