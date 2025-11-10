"""Test Notification API"""
import requests

BASE = "http://localhost:8008"
print("📧 Testing Notification Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Send email
r = requests.post(f"{BASE}/api/notifications/email", json={
    "to": "customer@example.com",
    "subject": "Order Confirmation",
    "body": "Your order #12345 has been confirmed!"
})
result = r.json()
print(f"2. Send Email: {r.status_code} - {result['message']}")

# Send SMS
r = requests.post(f"{BASE}/api/notifications/sms", json={
    "to": "+1234567890",
    "message": "Your verification code is 123456"
})
result = r.json()
print(f"3. Send SMS: {r.status_code} - {result['message']}")

print("\n✅ Notification Service tests complete!")

