"""Test Order API"""
import requests

BASE = "http://localhost:8004"
print("🧪 Testing Order Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Create order
order_data = {
    "items": [
        {"product_id": "11111111-1111-1111-1111-111111111111", "quantity": 2, "unit_price": 50.00},
        {"product_id": "22222222-2222-2222-2222-222222222222", "quantity": 1, "unit_price": 30.00}
    ],
    "shipping_address": {"street": "123 Main St", "city": "NYC", "country": "USA"},
    "payment_method": "CREDIT_CARD"
}
r = requests.post(f"{BASE}/api/orders/", json=order_data)
print(f"2. Create Order: {r.status_code}")
if r.status_code == 201:
    order = r.json()
    order_id = order["id"]
    print(f"   Order #{order['order_number']}: ${order['total']} ({len(order['items'])} items)")

# Get order
if order_id:
    r = requests.get(f"{BASE}/api/orders/{order_id}")
    print(f"3. Get Order: {r.status_code} - Status: {r.json()['status']}")

# List orders
r = requests.get(f"{BASE}/api/orders/")
print(f"4. List Orders: {r.status_code} - Found {len(r.json())} orders")

print("\n✅ Order Service tests complete!")

