"""Test Inventory API"""
import requests

BASE = "http://localhost:8007"
PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440000"

print("📦 Testing Inventory Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Reserve stock (auto-create if not exists)
r = requests.put(f"{BASE}/api/inventory/{PRODUCT_ID}/reserve", json={"quantity": 5})
inv = r.json()
print(f"2. Reserve Stock: {r.status_code} - Reserved: {inv['reserved']}, Available: {inv['available']}")

# Get inventory
r = requests.get(f"{BASE}/api/inventory/{PRODUCT_ID}")
inv = r.json()
print(f"3. Get Inventory: {r.status_code} - Total: {inv['quantity']}, Reserved: {inv['reserved']}, Available: {inv['available']}")

# Reserve more
r = requests.put(f"{BASE}/api/inventory/{PRODUCT_ID}/reserve", json={"quantity": 10})
inv = r.json()
print(f"4. Reserve More: {r.status_code} - Reserved: {inv['reserved']}, Available: {inv['available']}")

# Release stock
r = requests.put(f"{BASE}/api/inventory/{PRODUCT_ID}/release", json={"quantity": 5})
inv = r.json()
print(f"5. Release Stock: {r.status_code} - Reserved: {inv['reserved']}, Available: {inv['available']}")

print("\n✅ Inventory Service tests complete!")

