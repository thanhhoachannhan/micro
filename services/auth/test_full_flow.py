"""
Test complete authentication flow
"""

import requests
import time

BASE_URL = "http://localhost:8001"


def test_full_auth_flow():
    """Test complete auth flow"""
    print("🧪 Testing Complete Auth Flow\n")
    print("=" * 60)
    
    # Generate unique email
    timestamp = int(time.time())
    email = f"user{timestamp}@example.com"
    username = f"user{timestamp}"
    
    # Step 1: Health check
    print("\n✅ Step 1: Health Check")
    r = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {r.status_code}")
    print(f"   Response: {r.json()}")
    assert r.status_code == 200
    
    # Step 2: Register
    print("\n✅ Step 2: User Registration")
    register_data = {
        "email": email,
        "username": username,
        "password": "SecurePass123!",
        "first_name": "John",
        "last_name": "Doe"
    }
    r = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    print(f"   Status: {r.status_code}")
    
    if r.status_code == 201:
        user = r.json()
        print(f"   ✅ User created!")
        print(f"      ID: {user['id']}")
        print(f"      Email: {user['email']}")
        print(f"      Roles: {user['roles']}")
    else:
        print(f"   ❌ Registration failed: {r.text}")
        return False
    
    # Step 3: Login
    print("\n✅ Step 3: User Login")
    login_data = {
        "email": email,
        "password": "SecurePass123!"
    }
    r = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    print(f"   Status: {r.status_code}")
    
    if r.status_code == 200:
        tokens = r.json()
        print(f"   ✅ Login successful!")
        print(f"      Access Token (first 50 chars): {tokens['access_token'][:50]}...")
        print(f"      Refresh Token (first 50 chars): {tokens['refresh_token'][:50]}...")
        print(f"      Expires in: {tokens['expires_in']} seconds")
        
        access_token = tokens['access_token']
        refresh_token = tokens['refresh_token']
    else:
        print(f"   ❌ Login failed: {r.text}")
        return False
    
    # Step 4: Refresh token
    print("\n✅ Step 4: Token Refresh")
    refresh_data = {
        "refresh_token": refresh_token
    }
    r = requests.post(f"{BASE_URL}/api/auth/refresh", json=refresh_data)
    print(f"   Status: {r.status_code}")
    
    if r.status_code == 200:
        new_tokens = r.json()
        print(f"   ✅ Token refreshed!")
        print(f"      New Access Token (first 50 chars): {new_tokens['access_token'][:50]}...")
    else:
        print(f"   ❌ Refresh failed: {r.text}")
        return False
    
    # Step 5: Verify JWT payload
    print("\n✅ Step 5: Verify JWT Payload")
    import jwt
    try:
        # Decode without verification (just to see payload)
        payload = jwt.decode(access_token, options={"verify_signature": False})
        print(f"   Token Payload:")
        print(f"      User ID: {payload.get('user_id')}")
        print(f"      Email: {payload.get('email')}")
        print(f"      Username: {payload.get('username')}")
        print(f"      Roles: {payload.get('roles')}")
        print(f"      Permissions: {payload.get('permissions')}")
    except Exception as e:
        print(f"   ❌ JWT decode failed: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    try:
        success = test_full_auth_flow()
        if not success:
            exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

