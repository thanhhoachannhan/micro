"""
Quick API test for Auth Service
"""

import httpx
import asyncio
import sys


async def test_auth_service():
    """Test Auth Service APIs"""
    base_url = "http://localhost:8001"
    
    async with httpx.AsyncClient() as client:
        print("🔍 Testing Auth Service APIs...\n")
        
        # Test 1: Health check
        print("1. Testing health check...")
        response = await client.get(f"{base_url}/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}\n")
        
        # Test 2: Readiness check
        print("2. Testing readiness check...")
        response = await client.get(f"{base_url}/ready")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}\n")
        
        # Test 3: Register new user
        print("3. Testing user registration...")
        register_data = {
            "email": "test@example.com",
            "username": "testuser",
            "password": "TestPass123",
            "first_name": "Test",
            "last_name": "User"
        }
        response = await client.post(f"{base_url}/api/auth/register", json=register_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 201:
            user_data = response.json()
            print(f"   User ID: {user_data['id']}")
            print(f"   Email: {user_data['email']}")
            print(f"   Roles: {user_data['roles']}\n")
        else:
            print(f"   Error: {response.json()}\n")
        
        # Test 4: Login
        print("4. Testing user login...")
        login_data = {
            "email": "test@example.com",
            "password": "TestPass123"
        }
        response = await client.post(f"{base_url}/api/auth/login", json=login_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            tokens = response.json()
            print(f"   Access Token: {tokens['access_token'][:50]}...")
            print(f"   Refresh Token: {tokens['refresh_token'][:50]}...")
            print(f"   Expires In: {tokens['expires_in']} seconds\n")
            
            # Save tokens for next test
            access_token = tokens['access_token']
            refresh_token = tokens['refresh_token']
            
            # Test 5: Refresh token
            print("5. Testing token refresh...")
            refresh_data = {"refresh_token": refresh_token}
            response = await client.post(f"{base_url}/api/auth/refresh", json=refresh_data)
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                new_tokens = response.json()
                print(f"   New Access Token: {new_tokens['access_token'][:50]}...")
                print(f"   ✅ Token refresh successful!\n")
        else:
            print(f"   Error: {response.json()}\n")
        
        print("✅ All tests completed!")


if __name__ == "__main__":
    try:
        asyncio.run(test_auth_service())
    except KeyboardInterrupt:
        print("\n❌ Test interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
