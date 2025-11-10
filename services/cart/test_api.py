"""Test Cart API"""
import requests

BASE = "http://localhost:8005"
print("🛒 Testing Cart Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Get empty cart
r = requests.get(f"{BASE}/api/cart/?user_id=test-user")
print(f"2. Get Cart (empty): {r.status_code} - {r.json()}")

# Add item 1
r = requests.post(f"{BASE}/api/cart/items?user_id=test-user", json={
    "product_id": "prod-1",
    "quantity": 2,
    "price": 50.00
})
print(f"3. Add Item 1: {r.status_code} - Total: ${r.json()['total']}")

# Add item 2
r = requests.post(f"{BASE}/api/cart/items?user_id=test-user", json={
    "product_id": "prod-2",
    "quantity": 1,
    "price": 30.00
})
print(f"4. Add Item 2: {r.status_code} - Total: ${r.json()['total']}")

# Get cart
r = requests.get(f"{BASE}/api/cart/?user_id=test-user")
cart = r.json()
print(f"5. Get Cart: {r.status_code} - {len(cart['items'])} items, Total: ${cart['total']}")

# Update quantity
r = requests.put(f"{BASE}/api/cart/items/prod-1?user_id=test-user", json={"quantity": 3})
print(f"6. Update Quantity: {r.status_code} - New Total: ${r.json()['total']}")

# Remove item
r = requests.delete(f"{BASE}/api/cart/items/prod-2?user_id=test-user")
print(f"7. Remove Item: {r.status_code} - Remaining Total: ${r.json()['total']}")

# Clear cart
r = requests.delete(f"{BASE}/api/cart/?user_id=test-user")
print(f"8. Clear Cart: {r.status_code} - Items: {len(r.json()['items'])}")

print("\n✅ Cart Service tests complete!")

