"""Test Product API"""
import requests

BASE = "http://localhost:8003"
print("🧪 Testing Product Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Create category
cat = {"name": "Electronics", "slug": "electronics"}
r = requests.post(f"{BASE}/api/products/categories", json=cat)
print(f"2. Create Category: {r.status_code}")
cat_id = r.json()["id"] if r.status_code == 201 else None

# Create product
prod = {
    "name": "Laptop Pro 15",
    "description": "High performance laptop",
    "sku": "LP15-001",
    "price": 1299.99,
    "stock": 50,
    "category_id": cat_id
}
r = requests.post(f"{BASE}/api/products/", json=prod)
print(f"3. Create Product: {r.status_code}")
if r.status_code == 201:
    prod_id = r.json()["id"]
    print(f"   Product ID: {prod_id}")

# List products
r = requests.get(f"{BASE}/api/products/")
print(f"4. List Products: {r.status_code} - Found {len(r.json())} products")

# Get product
if prod_id:
    r = requests.get(f"{BASE}/api/products/{prod_id}")
    print(f"5. Get Product: {r.status_code} - {r.json()['name']}")

print("\n✅ Product Service tests complete!")

