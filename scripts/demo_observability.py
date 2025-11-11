"""
Demo Script: Observability in Action
Tạo traffic để xem Prometheus và Logs hoạt động
"""
import requests
import time
import random

BASE_URL = "http://localhost:3000"

def demo_prometheus_metrics():
    """Generate traffic to see metrics"""
    print("\n" + "="*70)
    print("DEMO: PROMETHEUS METRICS")
    print("="*70)
    print("\n1. Tạo traffic để Prometheus thu thập metrics...")
    print("   Mở Prometheus: http://localhost:9090")
    print("   Trong lúc script chạy, thử query:")
    print("   - process_resident_memory_bytes")
    print("   - rate(process_cpu_seconds_total[1m])")
    print("")
    
    # Create some traffic
    for i in range(10):
        try:
            # Health check
            resp = requests.get(f"{BASE_URL}/health")
            print(f"   [{i+1}/10] Gateway health: {resp.status_code}")
            
            # Auth check (will get 401, but generates metrics!)
            requests.get(f"{BASE_URL}/api/auth/me")
            
            # Product list
            requests.get(f"{BASE_URL}/api/products")
            
            time.sleep(2)  # Wait to see real-time updates
            
        except Exception as e:
            print(f"   Error: {e}")
    
    print("\n✅ Xong! Giờ check Prometheus:")
    print("   http://localhost:9090")
    print("   → Graph tab → Nhập query → Execute")

def demo_logs():
    """Generate events to see in logs"""
    print("\n" + "="*70)
    print("DEMO: STRUCTURED LOGS")
    print("="*70)
    print("\n2. Tạo events để xem trong logs...")
    print("   Mở terminal khác và chạy:")
    print("   tail -f logs/auth.log")
    print("")
    
    # Try to register (will create log entries)
    try:
        user_data = {
            "email": f"demo_{int(time.time())}@example.com",
            "password": "Demo123!@#",
            "username": f"demo_{int(time.time())}",
            "first_name": "Demo",
            "last_name": "User"
        }
        
        print("   Đang tạo user mới...")
        resp = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        
        if resp.status_code == 201:
            print(f"   ✅ User created: {user_data['email']}")
            
            # Login
            print("   Đang login...")
            login_data = {
                "email": user_data["email"],
                "password": user_data["password"]
            }
            resp = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
            
            if resp.status_code == 200:
                print(f"   ✅ Login successful!")
                token = resp.json()["access_token"]
                
                # Make authenticated requests
                headers = {"Authorization": f"Bearer {token}"}
                
                print("   Đang gọi APIs...")
                requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
                requests.get(f"{BASE_URL}/api/users/profile", headers=headers)
                
        print("\n✅ Xong! Check logs:")
        print("   tail -50 logs/auth.log")
        print("   grep 'Demo' logs/auth.log")
        
    except Exception as e:
        print(f"   Error: {e}")

def demo_rabbitmq_events():
    """Create order to see RabbitMQ events"""
    print("\n" + "="*70)
    print("DEMO: RABBITMQ EVENTS IN LOGS")
    print("="*70)
    print("\n3. Tạo order để xem RabbitMQ events...")
    print("   Mở 3 terminals và chạy:")
    print("   Terminal 1: tail -f logs/order.log")
    print("   Terminal 2: tail -f logs/inventory.log")
    print("   Terminal 3: tail -f logs/notification.log")
    print("")
    
    try:
        # Register & login
        user_data = {
            "email": f"buyer_{int(time.time())}@example.com",
            "password": "Buyer123!@#",
            "username": f"buyer_{int(time.time())}",
            "first_name": "Buyer",
            "last_name": "Test"
        }
        
        print("   Đang register user...")
        requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        
        print("   Đang login...")
        login_resp = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": user_data["email"],
                "password": user_data["password"]
            }
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get products
        print("   Đang lấy products...")
        products_resp = requests.get(f"{BASE_URL}/api/products", headers=headers)
        products = products_resp.json()
        
        if not products:
            print("   Không có products, tạo mới...")
            product_data = {
                "name": "Demo Product",
                "description": "For observability demo",
                "price": 99.99,
                "stock": 100,
                "category": "demo",
                "slug": f"demo-{int(time.time())}",
                "sku": f"DEMO-{int(time.time())}"
            }
            prod_resp = requests.post(
                f"{BASE_URL}/api/products",
                json=product_data,
                headers=headers
            )
            product_id = prod_resp.json()["id"]
        else:
            product_id = products[0]["id"]
        
        # Create order (triggers RabbitMQ!)
        print(f"\n   🎯 Đang tạo ORDER (sẽ trigger RabbitMQ events)...")
        order_data = {
            "items": [
                {
                    "product_id": product_id,
                    "quantity": random.randint(1, 5),
                    "unit_price": 99.99
                }
            ],
            "shipping_address": {
                "street": "123 Demo St",
                "city": "Demo City",
                "state": "DC",
                "zip_code": "12345",
                "country": "Demo"
            }
        }
        
        order_resp = requests.post(
            f"{BASE_URL}/api/orders",
            json=order_data,
            headers=headers
        )
        
        if order_resp.status_code == 201:
            order = order_resp.json()
            order_num = order["order_number"]
            print(f"   ✅ Order created: {order_num}")
            print(f"   Total: ${order['total']}")
            
            print("\n   Đang đợi RabbitMQ consumers xử lý...")
            time.sleep(3)
            
            print("\n✅ Xong! Check logs để thấy event flow:")
            print(f"\n   1. Order Service (published event):")
            print(f"      grep '{order_num}' logs/order.log")
            print(f"\n   2. Inventory Service (consumed event):")
            print(f"      grep '{order_num}' logs/inventory.log")
            print(f"\n   3. Notification Service (consumed event):")
            print(f"      grep '{order_num}' logs/notification.log")
            
            print("\n   Hoặc xem RabbitMQ UI:")
            print("   http://localhost:15672 (rabbitmq/rabbitmq123)")
            
        else:
            print(f"   ❌ Order failed: {order_resp.status_code}")
            print(f"   Response: {order_resp.text}")
            
    except Exception as e:
        print(f"   Error: {e}")
        import traceback
        traceback.print_exc()

def show_current_metrics():
    """Show current system metrics"""
    print("\n" + "="*70)
    print("CURRENT SYSTEM METRICS")
    print("="*70)
    
    try:
        # Check Prometheus targets
        print("\n📊 Prometheus Targets:")
        resp = requests.get("http://localhost:9090/api/v1/targets")
        data = resp.json()
        
        up_count = 0
        down_count = 0
        
        for target in data["data"]["activeTargets"]:
            job = target["labels"]["job"]
            health = target["health"]
            
            if health == "up":
                up_count += 1
                status = "✅"
            else:
                down_count += 1
                status = "❌"
            
            print(f"   {status} {job}: {health}")
        
        print(f"\n   Summary: {up_count} UP, {down_count} DOWN")
        
        # Check RabbitMQ queues
        print("\n🐰 RabbitMQ Queues:")
        resp = requests.get(
            "http://localhost:15672/api/queues/%2F",
            auth=("rabbitmq", "rabbitmq123")
        )
        queues = resp.json()
        
        for queue in queues:
            if 'order' in queue['name']:
                name = queue['name']
                consumers = queue.get('consumers', 0)
                messages = queue.get('messages', 0)
                
                status = "✅" if consumers > 0 and messages == 0 else "⚠️"
                print(f"   {status} {name}:")
                print(f"      Consumers: {consumers}")
                print(f"      Messages: {messages}")
        
    except Exception as e:
        print(f"   Error: {e}")

def main():
    """Run observability demo"""
    print("\n" + "="*70)
    print("OBSERVABILITY DEMO - PROMETHEUS + LOGS + RABBITMQ")
    print("="*70)
    
    # Show current state
    show_current_metrics()
    
    print("\n\nChọn demo:")
    print("  1. Prometheus Metrics (tạo traffic)")
    print("  2. Structured Logs (tạo events)")
    print("  3. RabbitMQ Events (tạo order)")
    print("  4. All (chạy hết)")
    print("  0. Exit")
    
    choice = input("\nNhập lựa chọn (0-4): ").strip()
    
    if choice == "1":
        demo_prometheus_metrics()
    elif choice == "2":
        demo_logs()
    elif choice == "3":
        demo_rabbitmq_events()
    elif choice == "4":
        demo_prometheus_metrics()
        demo_logs()
        demo_rabbitmq_events()
    elif choice == "0":
        print("Bye!")
        return
    else:
        print("Invalid choice!")
    
    print("\n" + "="*70)
    print("🎓 ĐỀ XUẤT TIẾP THEO:")
    print("="*70)
    print("\n1. Mở Prometheus: http://localhost:9090")
    print("   → Thử queries trong doc")
    print("\n2. Mở Grafana: http://localhost:3001")
    print("   → Tạo dashboard từ metrics")
    print("\n3. Xem logs:")
    print("   tail -f logs/order.log")
    print("   grep 'ERROR' logs/*.log")
    print("\n4. Đọc guide đầy đủ:")
    print("   .md/docs/17-observability-guide.md")
    print("")

if __name__ == "__main__":
    main()

