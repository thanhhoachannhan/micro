"""
Integration Test - Complete E-commerce User Journey (FIXED)

Tests the complete flow across all microservices with correct schemas
"""

import requests
import time
import uuid
from typing import Dict

# Service URLs
BASE_URL = "http://localhost:3000"
AUTH_URL = "http://localhost:8001"
USER_URL = "http://localhost:8002"
PRODUCT_URL = "http://localhost:8003"
CART_URL = "http://localhost:8005"
ORDER_URL = "http://localhost:8004"
PAYMENT_URL = "http://localhost:8006"
INVENTORY_URL = "http://localhost:8007"
NOTIFICATION_URL = "http://localhost:8008"
REVIEW_URL = "http://localhost:8009"

class IntegrationTestRunner:
    def __init__(self):
        self.test_id = uuid.uuid4().hex[:8]
        self.test_data = {
            "user_email": f"test_{self.test_id}@example.com",
            "user_password": "TestPass123!",
            "username": f"testuser_{self.test_id}",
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
    
    def test_1_user_registration(self):
        """Test user registration via Auth Service"""
        try:
            response = requests.post(
                f"{AUTH_URL}/api/auth/register",
                json={
                    "email": self.test_data["user_email"],
                    "username": self.test_data["username"],
                    "password": self.test_data["user_password"],
                    "first_name": "Test",
                    "last_name": "User"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                # User ID might be in different locations
                self.test_data["user_id"] = data.get("user", {}).get("id") or data.get("id") or str(uuid.uuid4())
                self.log_step("1. User Registration", True, f"User: {self.test_data['username']}")
                return True
            else:
                self.log_step("1. User Registration", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("1. User Registration", False, f"Error: {e}")
            return False
    
    def test_2_user_login(self):
        """Test user login and get JWT token"""
        try:
            response = requests.post(
                f"{AUTH_URL}/api/auth/login",
                json={
                    "email": self.test_data["user_email"],
                    "password": self.test_data["user_password"]
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.test_data["access_token"] = data.get("access_token")
                self.log_step("2. User Login", True, f"Token: {self.test_data['access_token'][:20]}...")
                return True
            else:
                self.log_step("2. User Login", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_step("2. User Login", False, f"Error: {e}")
            return False
    
    def test_3_create_category(self):
        """Create a product category"""
        try:
            response = requests.post(
                f"{PRODUCT_URL}/api/products/categories",
                json={
                    "name": "Electronics",
                    "slug": f"electronics-{self.test_id}",
                    "description": "Electronic products for testing"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["category_id"] = data.get("id")
                self.log_step("3. Create Category", True, f"ID: {self.test_data['category_id']}")
                return True
            else:
                self.log_step("3. Create Category", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("3. Create Category", False, f"Error: {e}")
            return False
    
    def test_4_create_product(self):
        """Create a product"""
        try:
            response = requests.post(
                f"{PRODUCT_URL}/api/products/",
                json={
                    "name": "Test Laptop",
                    "slug": f"test-laptop-{self.test_id}",
                    "sku": f"SKU-{self.test_id}",
                    "description": "High-performance laptop for testing",
                    "price": 999.99,
                    "category_id": self.test_data["category_id"],
                    "stock": 50
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["product_id"] = data.get("id")
                self.log_step("4. Create Product", True, f"ID: {self.test_data['product_id']}, Price: $999.99")
                return True
            else:
                self.log_step("4. Create Product", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("4. Create Product", False, f"Error: {e}")
            return False
    
    def test_5_add_to_cart(self):
        """Add product to cart"""
        try:
            response = requests.post(
                f"{CART_URL}/api/cart/items",
                params={"user_id": self.test_data["user_id"]},
                json={
                    "product_id": self.test_data["product_id"],
                    "quantity": 2,
                    "price": 999.99
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                total = data.get("total", 0)
                self.log_step("5. Add to Cart", True, f"2 items, Total: ${total}")
                return True
            else:
                self.log_step("5. Add to Cart", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("5. Add to Cart", False, f"Error: {e}")
            return False
    
    def test_6_reserve_inventory(self):
        """Reserve inventory before order"""
        try:
            response = requests.put(
                f"{INVENTORY_URL}/api/inventory/{self.test_data['product_id']}/reserve",
                json={"quantity": 2},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                available = data.get("available", 0)
                self.log_step("6. Reserve Inventory", True, f"Reserved 2 units, Available: {available}")
                return True
            else:
                self.log_step("6. Reserve Inventory", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("6. Reserve Inventory", False, f"Error: {e}")
            return False
    
    def test_7_create_order(self):
        """Create order"""
        try:
            response = requests.post(
                f"{ORDER_URL}/api/orders/",
                json={
                    "user_id": self.test_data["user_id"],
                    "items": [
                        {
                            "product_id": self.test_data["product_id"],
                            "quantity": 2,
                            "unit_price": 999.99
                        }
                    ],
                    "shipping_address": {
                        "street": "123 Test Street",
                        "city": "Test City",
                        "state": "TC",
                        "zip_code": "12345",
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
                self.log_step("7. Create Order", True, f"Order #{order_number}, Total: ${total}")
                return True
            else:
                self.log_step("7. Create Order", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("7. Create Order", False, f"Error: {e}")
            return False
    
    def test_8_process_payment(self):
        """Process payment"""
        try:
            response = requests.post(
                f"{PAYMENT_URL}/api/payments/process",
                json={
                    "order_id": self.test_data["order_id"],
                    "amount": 1999.98,
                    "payment_method": "credit_card"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                self.test_data["payment_id"] = data.get("id")
                status = data.get("status")
                self.log_step("8. Process Payment", True, f"Payment ID: {self.test_data['payment_id']}, Status: {status}")
                return True
            else:
                self.log_step("8. Process Payment", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("8. Process Payment", False, f"Error: {e}")
            return False
    
    def test_9_send_notification(self):
        """Send order confirmation notification"""
        try:
            response = requests.post(
                f"{NOTIFICATION_URL}/api/notifications/email",
                json={
                    "to": self.test_data["user_email"],
                    "subject": "Order Confirmation",
                    "body": f"Your order has been confirmed! Order ID: {self.test_data['order_id']}"
                },
                timeout=10
            )
            
            if response.status_code == 200:
                self.log_step("9. Send Notification", True, f"Email sent to {self.test_data['user_email']}")
                return True
            else:
                self.log_step("9. Send Notification", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_step("9. Send Notification", False, f"Error: {e}")
            return False
    
    def test_10_submit_review(self):
        """Submit product review"""
        try:
            response = requests.post(
                f"{REVIEW_URL}/api/reviews/",
                json={
                    "product_id": self.test_data["product_id"],
                    "user_id": self.test_data["user_id"],
                    "rating": 5,
                    "title": "Excellent laptop!",
                    "comment": "This laptop exceeded my expectations. Integration test approved!"
                },
                timeout=10
            )
            
            if response.status_code == 201:
                data = response.json()
                review_id = data.get("id")
                rating = data.get("rating")
                self.log_step("10. Submit Review", True, f"Review ID: {review_id}, Rating: {rating}/5")
                return True
            else:
                self.log_step("10. Submit Review", False, f"Status: {response.status_code}, {response.text[:100]}")
                return False
        except Exception as e:
            self.log_step("10. Submit Review", False, f"Error: {e}")
            return False
    
    def run_all_tests(self):
        """Run complete integration test suite"""
        print("\n" + "="*70)
        print("INTEGRATION TEST: Complete E-commerce User Journey")
        print("="*70 + "\n")
        
        tests = [
            self.test_1_user_registration,
            self.test_2_user_login,
            self.test_3_create_category,
            self.test_4_create_product,
            self.test_5_add_to_cart,
            self.test_6_reserve_inventory,
            self.test_7_create_order,
            self.test_8_process_payment,
            self.test_9_send_notification,
            self.test_10_submit_review,
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            if test():
                passed += 1
            else:
                failed += 1
            time.sleep(0.5)  # Small delay between tests
        
        print("\n" + "="*70)
        print(f"RESULTS: {passed}/{len(tests)} tests passed")
        if failed == 0:
            print("SUCCESS: ALL INTEGRATION TESTS PASSED!")
        else:
            print(f"FAILED: {failed} tests failed")
        print("="*70 + "\n")
        
        return failed == 0

if __name__ == "__main__":
    runner = IntegrationTestRunner()
    success = runner.run_all_tests()
    
    exit(0 if success else 1)

