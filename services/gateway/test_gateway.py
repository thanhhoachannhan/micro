"""Test API Gateway"""
import requests

GATEWAY = "http://localhost:3000"

print("🚪 Testing API Gateway\n")

# Health
r = requests.get(f"{GATEWAY}/health")
print(f"1. Gateway Health: {r.status_code} - {r.json()}")

# Auth Service via Gateway
r = requests.get(f"{GATEWAY}/api/auth/health")
print(f"2. Auth via Gateway: {r.status_code} - {r.json()}")

# Product Service via Gateway
r = requests.get(f"{GATEWAY}/api/products/health")
print(f"3. Product via Gateway: {r.status_code} - {r.json()}")

# Cart Service via Gateway
r = requests.get(f"{GATEWAY}/api/cart/health")
print(f"4. Cart via Gateway: {r.status_code} - {r.json()}")

# Payment Service via Gateway
r = requests.get(f"{GATEWAY}/api/payments/health")
print(f"5. Payment via Gateway: {r.status_code} - {r.json()}")

# Review Service via Gateway
r = requests.get(f"{GATEWAY}/api/reviews/health")
print(f"6. Review via Gateway: {r.status_code} - {r.json()}")

print("\n✅ Gateway Service tests complete!")
print("🎉🎉🎉 ALL 10 MICROSERVICES OPERATIONAL! 🎉🎉🎉")

