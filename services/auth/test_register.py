"""Debug registration endpoint"""
import requests

url = "http://localhost:8001/api/auth/register"
data = {
    "email": "test3@example.com",
    "username": "test3",
    "password": "TestPass123",
    "first_name": "Test",
    "last_name": "User"
}

try:
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    print(f"Headers: {response.headers}")
    print(f"Text: {response.text[:500]}")
    
    if response.status_code == 200 or response.status_code == 201:
        print(f"JSON: {response.json()}")
except Exception as e:
    print(f"Error: {e}")

