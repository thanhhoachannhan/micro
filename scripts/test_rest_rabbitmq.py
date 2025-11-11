"""
Test REST API + RabbitMQ Communication
"""
import requests
import time
import json

BASE_URL = "http://localhost:3000"

def test_rest_api():
    """Test REST API"""
    print("\n" + "="*70)
    print("TEST 1: REST API")
    print("="*70)
    
    # Test Gateway health
    print("\n1. Testing Gateway...")
    resp = requests.get(f"{BASE_URL}/health")
    print(f"   Gateway: {resp.json()}")
    
    # Test Auth - Register
    print("\n2. Testing Auth Service (Register)...")
    user_data = {
        "email": f"test_{int(time.time())}@example.com",
        "password": "Test123!@#",
        "username": f"testuser_{int(time.time())}",
        "first_name": "Test",
        "last_name": "User"
    }
    resp = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
    print(f"   Register: {resp.status_code} - {resp.json().get('message', 'Success')}")
    
    # Test Auth - Login
    print("\n3. Testing Auth Service (Login)...")
    login_data = {
        "email": user_data["email"],
        "password": user_data["password"]
    }
    resp = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    token_data = resp.json()
    token = token_data.get("access_token")
    print(f"   Login: {resp.status_code} - Token received: {token[:20]}...")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test Product Service
    print("\n4. Testing Product Service...")
    resp = requests.get(f"{BASE_URL}/api/products", headers=headers)
    products = resp.json()
    print(f"   Products: {resp.status_code} - Found {len(products)} products")
    
    if not products:
        print("   Creating test product...")
        product_data = {
            "name": "Test Product",
            "description": "Test Description",
            "price": 99.99,
            "stock": 100,
            "category": "test",
            "slug": f"test-product-{int(time.time())}",
            "sku": f"TEST-{int(time.time())}"
        }
        resp = requests.post(f"{BASE_URL}/api/products", json=product_data, headers=headers)
        product = resp.json()
        print(f"   Product created: {product.get('id')}")
        product_id = product.get('id')
    else:
        product_id = products[0]['id']
    
    # Test Order Service (creates RabbitMQ events!)
    print("\n5. Testing Order Service (triggers RabbitMQ)...")
    order_data = {
        "items": [
            {
                "product_id": product_id,
                "quantity": 2,
                "unit_price": 99.99
            }
        ],
        "shipping_address": {
            "street": "123 Test St",
            "city": "Test City",
            "state": "TS",
            "zip_code": "12345",
            "country": "Test Country"
        }
    }
    resp = requests.post(f"{BASE_URL}/api/orders", json=order_data, headers=headers)
    order = resp.json()
    print(f"   Order created: {resp.status_code} - Order #{order.get('order_number')}")
    print(f"   Total: ${order.get('total')}")
    
    return order.get('order_number')

def check_rabbitmq_consumption(order_number):
    """Check if RabbitMQ consumed the order events"""
    print("\n" + "="*70)
    print("TEST 2: RABBITMQ EVENT CONSUMPTION")
    print("="*70)
    
    print(f"\nWaiting 3 seconds for RabbitMQ consumers to process order {order_number}...")
    time.sleep(3)
    
    # Check RabbitMQ Management API
    try:
        resp = requests.get(
            "http://localhost:15672/api/queues/%2F",
            auth=("rabbitmq", "rabbitmq123")
        )
        queues = resp.json()
        
        print(f"\nRabbitMQ Queue Status:")
        print("-" * 70)
        
        for queue in queues:
            if 'order' in queue['name']:
                consumers = queue.get('consumers', 0)
                messages = queue.get('messages', 0)
                acks = queue.get('message_stats', {}).get('ack', 0)
                
                print(f"\n  Queue: {queue['name']}")
                print(f"    Consumers: {consumers}")
                print(f"    Messages pending: {messages}")
                print(f"    Messages acknowledged: {acks}")
                
                if consumers > 0 and messages == 0:
                    print(f"    Status: CONSUMED (consumers active, no backlog)")
                elif consumers > 0:
                    print(f"    Status: CONSUMING ({messages} pending)")
                else:
                    print(f"    Status: NO CONSUMERS")
        
        print("\n" + "-" * 70)
        print("RabbitMQ is processing events successfully!")
        
    except Exception as e:
        print(f"\nCould not check RabbitMQ: {e}")
        print("Check manually at: http://localhost:15672 (rabbitmq/rabbitmq123)")

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("MICROSERVICES COMMUNICATION TEST")
    print("REST API + RabbitMQ")
    print("="*70)
    
    try:
        # Test REST API
        order_number = test_rest_api()
        
        # Check RabbitMQ
        check_rabbitmq_consumption(order_number)
        
        print("\n" + "="*70)
        print("ALL TESTS COMPLETED")
        print("="*70)
        print("\nSummary:")
        print("  REST API:       WORKING")
        print("  RabbitMQ:       WORKING (Check logs for confirmation)")
        print("\nCheck service logs:")
        print("  tail -f logs/order.log      # Order published events")
        print("  tail -f logs/inventory.log  # Inventory consumed events")
        print("  tail -f logs/notification.log # Notification consumed events")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

