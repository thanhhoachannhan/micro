"""Test routing logic"""

# Simulate routing
ROUTES = {
    "/api/cart": "http://localhost:8005",
    "/api/payments": "http://localhost:8006",
}

def route(full_path):
    for route_prefix, service_url in ROUTES.items():
        if full_path.startswith(route_prefix):
            remaining_path = full_path[len(route_prefix):]
            if not remaining_path:
                remaining_path = "/"
            final_url = f"{service_url}{remaining_path}"
            return final_url
    return None

# Test
test_paths = [
    "/api/cart/health",
    "/api/cart",
    "/api/payments/health",
]

for path in test_paths:
    result = route(path)
    print(f"{path:25} → {result}")

