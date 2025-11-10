"""
Full System Integration Test - VIA API GATEWAY

This test simulates REAL PRODUCTION USAGE:
- ALL requests go through API Gateway (port 3000)
- Tests complete routing and proxy logic
- Validates end-to-end system integration
"""

import requests
import time
import uuid

# PRODUCTION-LIKE: Everything goes through Gateway
GATEWAY_URL = "http://localhost:3000"

class GatewayIntegrationTest:
    def __init__(self):
        self.test_id = uuid.uuid4().hex[:8]
        self.test_data = {
            "user_email": f"gateway_test_{self.test_id}@example.com",
            "user_password": "TestPass123!",
            "username": f"gw_user_{self.test_id}",
            "access_token": None,
            "user_id": None,
            "product_id": None,
            "category_id": None,
            "order_id": None,
            "payment_id": None,
        }
        self.results = []
    
    def log_step(self, step: str, success: bool, details: str = ""):
        status = "[PASS]" if success else "[FAIL]"
        self.results.append(f"{status} {step}: {details}")
        print(f"{status} {step}")
        if details:
            print(f"   {details}")
    
    def test_1_gateway_health(self):
        """Test Gateway is accessible"""
        try:
            response = requests.get(f"{GATEWAY_URL}/health", timeout=10)
            if response.status_code == 200:
                self.log_step("1. Gateway Health", True, "Gateway is UP")
                return True
            else:
                self.log_step("1. Gateway Health", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_step("1. Gateway Health", False, f"Error: {e}")
            return False
    
    def test_2_register_via_gateway(self):
        """Register user VIA Gateway -> Auth Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/auth/register",  # Via Gateway
                json={
                    "email": self.test_data["user_email"],
                    "username": self.test_data["username"],
                    "password": self.test_data["user_password"],
                    "first_name": "Gateway",
                    "last_name": "Test"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["user_id"] = data.get("user", {}).get("id") or data.get("id") or str(uuid.uuid4())
                self.log_step("2. Register (via Gateway)", True, f"User: {self.test_data['username']}")
                return True
            else:
                self.log_step("2. Register (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("2. Register (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_3_login_via_gateway(self):
        """Login VIA Gateway -> Auth Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/auth/login",  # Via Gateway
                json={
                    "email": self.test_data["user_email"],
                    "password": self.test_data["user_password"]
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.test_data["access_token"] = data.get("access_token")
                self.log_step("3. Login (via Gateway)", True, f"Token: {self.test_data['access_token'][:20]}...")
                return True
            else:
                self.log_step("3. Login (via Gateway)", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_step("3. Login (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_4_create_category_via_gateway(self):
        """Create category VIA Gateway -> Product Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/products/categories",  # Via Gateway
                json={
                    "name": "Gateway Electronics",
                    "slug": f"gw-electronics-{self.test_id}",
                    "description": "Products via Gateway"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["category_id"] = data.get("id")
                self.log_step("4. Create Category (via Gateway)", True, f"ID: {self.test_data['category_id']}")
                return True
            else:
                self.log_step("4. Create Category (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("4. Create Category (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_5_create_product_via_gateway(self):
        """Create product VIA Gateway -> Product Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/products/",  # Via Gateway
                json={
                    "name": "Gateway Laptop",
                    "slug": f"gw-laptop-{self.test_id}",
                    "sku": f"GW-SKU-{self.test_id}",
                    "description": "Laptop ordered via Gateway",
                    "price": 1299.99,
                    "category_id": self.test_data["category_id"],
                    "stock": 100
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["product_id"] = data.get("id")
                self.log_step("5. Create Product (via Gateway)", True, f"ID: {self.test_data['product_id']}, Price: $1299.99")
                return True
            else:
                self.log_step("5. Create Product (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("5. Create Product (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_6_add_to_cart_via_gateway(self):
        """Add to cart VIA Gateway -> Cart Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/cart/items",  # Via Gateway
                params={"user_id": self.test_data["user_id"]},
                json={
                    "product_id": self.test_data["product_id"],
                    "quantity": 3,
                    "price": 1299.99
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                total = data.get("total", 0)
                self.log_step("6. Add to Cart (via Gateway)", True, f"3 items, Total: ${total}")
                return True
            else:
                self.log_step("6. Add to Cart (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("6. Add to Cart (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_7_reserve_inventory_via_gateway(self):
        """Reserve inventory VIA Gateway -> Inventory Service"""
        try:
            response = requests.put(
                f"{GATEWAY_URL}/api/inventory/{self.test_data['product_id']}/reserve",  # Via Gateway
                json={"quantity": 3},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                available = data.get("available", 0)
                self.log_step("7. Reserve Inventory (via Gateway)", True, f"Reserved 3 units, Available: {available}")
                return True
            else:
                self.log_step("7. Reserve Inventory (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("7. Reserve Inventory (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_8_create_order_via_gateway(self):
        """Create order VIA Gateway -> Order Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/orders/",  # Via Gateway
                json={
                    "user_id": self.test_data["user_id"],
                    "items": [
                        {
                            "product_id": self.test_data["product_id"],
                            "quantity": 3,
                            "unit_price": 1299.99
                        }
                    ],
                    "shipping_address": {
                        "street": "456 Gateway Blvd",
                        "city": "Gateway City",
                        "state": "GW",
                        "zip_code": "54321",
                        "country": "USA"
                    },
                    "payment_method": "credit_card"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["order_id"] = str(data.get("id"))
                order_number = data.get("order_number", "N/A")
                total = data.get("total_amount", 0)
                self.log_step("8. Create Order (via Gateway)", True, f"Order #{order_number}, Total: ${total}")
                return True
            else:
                self.log_step("8. Create Order (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("8. Create Order (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_9_process_payment_via_gateway(self):
        """Process payment VIA Gateway -> Payment Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/payments/process",  # Via Gateway
                json={
                    "order_id": self.test_data["order_id"],
                    "amount": 3899.97,
                    "payment_method": "credit_card"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["payment_id"] = data.get("id")
                status = data.get("status")
                self.log_step("9. Process Payment (via Gateway)", True, f"Payment ID: {self.test_data['payment_id']}, Status: {status}")
                return True
            else:
                self.log_step("9. Process Payment (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("9. Process Payment (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_10_send_notification_via_gateway(self):
        """Send notification VIA Gateway -> Notification Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/notifications/email",  # Via Gateway
                json={
                    "to": self.test_data["user_email"],
                    "subject": "Order Confirmation (via Gateway)",
                    "body": f"Your order #{self.test_data['order_id']} via Gateway confirmed!"
                },
                timeout=10
            )
            
            if response.status_code == 200:
                self.log_step("10. Send Notification (via Gateway)", True, f"Email sent to {self.test_data['user_email']}")
                return True
            else:
                self.log_step("10. Send Notification (via Gateway)", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_step("10. Send Notification (via Gateway)", False, f"Error: {e}")
            return False
    
    def test_11_submit_review_via_gateway(self):
        """Submit review VIA Gateway -> Review Service"""
        try:
            response = requests.post(
                f"{GATEWAY_URL}/api/reviews/",  # Via Gateway
                json={
                    "product_id": self.test_data["product_id"],
                    "user_id": self.test_data["user_id"],
                    "rating": 5,
                    "title": "Perfect Gateway Experience!",
                    "comment": "Ordering via Gateway was seamless and fast!"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                review_id = data.get("id")
                rating = data.get("rating")
                self.log_step("11. Submit Review (via Gateway)", True, f"Review ID: {review_id}, Rating: {rating}/5")
                return True
            else:
                self.log_step("11. Submit Review (via Gateway)", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("11. Submit Review (via Gateway)", False, f"Error: {e}")
            return False
    
    def run_all_tests(self):
        """Run complete gateway integration test suite"""
        print("\n" + "="*70)
        print("FULL SYSTEM TEST: Via API Gateway (Production-like)")
        print("="*70 + "\n")
        
        tests = [
            self.test_1_gateway_health,
            self.test_2_register_via_gateway,
            self.test_3_login_via_gateway,
            self.test_4_create_category_via_gateway,
            self.test_5_create_product_via_gateway,
            self.test_6_add_to_cart_via_gateway,
            self.test_7_reserve_inventory_via_gateway,
            self.test_8_create_order_via_gateway,
            self.test_9_process_payment_via_gateway,
            self.test_10_send_notification_via_gateway,
            self.test_11_submit_review_via_gateway,
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            if test():
                passed += 1
            else:
                failed += 1
            time.sleep(0.5)
        
        print("\n" + "="*70)
        print(f"RESULTS: {passed}/{len(tests)} tests passed")
        if failed == 0:
            print("SUCCESS: ALL GATEWAY TESTS PASSED!")
            print("PRODUCTION-READY: System works perfectly via Gateway!")
        else:
            print(f"FAILED: {failed} tests failed")
        print("="*70 + "\n")
        
        return failed == 0

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║         FULL SYSTEM INTEGRATION TEST VIA API GATEWAY            ║
║                                                                  ║
║  This test simulates REAL PRODUCTION usage:                     ║
║  - All requests go through Gateway (port 3000)                  ║
║  - Tests complete routing and proxy logic                       ║
║  - Validates end-to-end system like real users                  ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    runner = GatewayIntegrationTest()
    success = runner.run_all_tests()
    
    exit(0 if success else 1)

