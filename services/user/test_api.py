"""Test User Service API"""

import requests
import time

BASE_URL = "http://localhost:8002"
user_id = "550e8400-e29b-41d4-a716-446655440000"  # Test UUID

print("🧪 Testing User Service\n")

# Health check
r = requests.get(f"{BASE_URL}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Create/Update profile
profile_data = {
    "first_name": "John",
    "last_name": "Doe",
    "phone": "+1234567890"
}
r = requests.put(f"{BASE_URL}/api/users/{user_id}", json=profile_data)
print(f"2. Update Profile: {r.status_code}")
if r.status_code == 200:
    print(f"   {r.json()}")

# Get profile
r = requests.get(f"{BASE_URL}/api/users/{user_id}")
print(f"3. Get Profile: {r.status_code}")
if r.status_code == 200:
    print(f"   {r.json()}")

# Add address
address_data = {
    "recipient_name": "John Doe",
    "phone": "+1234567890",
    "address_line1": "123 Main St",
    "city": "New York",
    "country": "USA",
    "is_default": True
}
r = requests.post(f"{BASE_URL}/api/users/{user_id}/addresses", json=address_data)
print(f"4. Add Address: {r.status_code}")
if r.status_code == 200:
    print(f"   {r.json()}")

# Get addresses
r = requests.get(f"{BASE_URL}/api/users/{user_id}/addresses")
print(f"5. Get Addresses: {r.status_code}")
if r.status_code == 200:
    print(f"   Found {len(r.json())} addresses")

print("\n✅ User Service tests complete!")

