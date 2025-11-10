"""Test Payment API"""
import requests
import uuid

BASE = "http://localhost:8006"
print("💳 Testing Payment Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Process payment 1
order_id = str(uuid.uuid4())
r = requests.post(f"{BASE}/api/payments/process", json={
    "order_id": order_id,
    "amount": 199.99,
    "payment_method": "credit_card"
})
payment = r.json()
print(f"2. Process Payment: {r.status_code} - Status: {payment['status']}, Amount: ${payment['amount']}")
payment_id = payment['id']

# Get payment
r = requests.get(f"{BASE}/api/payments/{payment_id}")
print(f"3. Get Payment: {r.status_code} - Status: {r.json()['status']}")

# Process another payment
r = requests.post(f"{BASE}/api/payments/process", json={
    "order_id": str(uuid.uuid4()),
    "amount": 99.50,
    "payment_method": "paypal"
})
print(f"4. Process Payment 2: {r.status_code} - Status: {r.json()['status']}")

print("\n✅ Payment Service tests complete!")

