"""Test Review API"""
import requests
import uuid

BASE = "http://localhost:8009"
PRODUCT_ID = str(uuid.uuid4())
USER_ID = str(uuid.uuid4())

print("⭐ Testing Review Service\n")

# Health
r = requests.get(f"{BASE}/health")
print(f"1. Health: {r.status_code} - {r.json()}")

# Create review 1
r = requests.post(f"{BASE}/api/reviews/", json={
    "product_id": PRODUCT_ID,
    "user_id": USER_ID,
    "rating": 5,
    "comment": "Excellent product!"
})
review = r.json()
print(f"2. Create Review 1: {r.status_code} - Rating: {review['rating']}")

# Create review 2
r = requests.post(f"{BASE}/api/reviews/", json={
    "product_id": PRODUCT_ID,
    "user_id": str(uuid.uuid4()),
    "rating": 4,
    "comment": "Good quality"
})
print(f"3. Create Review 2: {r.status_code} - Rating: {r.json()['rating']}")

# Get product reviews
r = requests.get(f"{BASE}/api/reviews/product/{PRODUCT_ID}")
reviews = r.json()
print(f"4. Get Reviews: {r.status_code} - Count: {len(reviews)}")

# Get rating stats
r = requests.get(f"{BASE}/api/reviews/product/{PRODUCT_ID}/stats")
stats = r.json()
print(f"5. Rating Stats: {r.status_code} - Avg: {stats['average_rating']}, Total: {stats['total_reviews']}")

print("\n✅ Review Service tests complete!")

