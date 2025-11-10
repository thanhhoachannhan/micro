"""Cart service with Redis"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))

from common.cache.redis_client import RedisClient
from typing import Dict, List
from decimal import Decimal
from core.config import settings

class CartService:
    """Cart operations using Redis"""
    
    def __init__(self):
        self.redis = RedisClient(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            db=settings.REDIS_DB
        )
        self.ttl = settings.CART_TTL_DAYS * 86400  # Convert to seconds
    
    def _get_cart_key(self, user_id: str) -> str:
        return f"cart:{user_id}"
    
    async def get_cart(self, user_id: str) -> Dict:
        """Get user's cart"""
        cart_key = self._get_cart_key(user_id)
        cart = await self.redis.get(cart_key)
        
        if not cart:
            return {"user_id": user_id, "items": [], "total": 0.0}
        
        return cart
    
    async def add_item(self, user_id: str, product_id: str, quantity: int, price: float):
        """Add item to cart"""
        cart = await self.get_cart(user_id)
        items = cart.get("items", [])
        
        # Check if product already in cart
        existing = next((item for item in items if item["product_id"] == product_id), None)
        
        if existing:
            existing["quantity"] += quantity
        else:
            items.append({
                "product_id": product_id,
                "quantity": quantity,
                "price": price
            })
        
        # Calculate total
        total = sum(item["quantity"] * item["price"] for item in items)
        
        cart = {"user_id": user_id, "items": items, "total": total}
        
        # Save to Redis
        cart_key = self._get_cart_key(user_id)
        await self.redis.set(cart_key, cart, ttl=self.ttl)
        
        return cart
    
    async def update_quantity(self, user_id: str, product_id: str, quantity: int):
        """Update item quantity"""
        cart = await self.get_cart(user_id)
        items = cart.get("items", [])
        
        for item in items:
            if item["product_id"] == product_id:
                if quantity <= 0:
                    items.remove(item)
                else:
                    item["quantity"] = quantity
                break
        
        total = sum(item["quantity"] * item["price"] for item in items)
        cart = {"user_id": user_id, "items": items, "total": total}
        
        cart_key = self._get_cart_key(user_id)
        await self.redis.set(cart_key, cart, ttl=self.ttl)
        
        return cart
    
    async def remove_item(self, user_id: str, product_id: str):
        """Remove item from cart"""
        return await self.update_quantity(user_id, product_id, 0)
    
    async def clear_cart(self, user_id: str):
        """Clear entire cart"""
        cart_key = self._get_cart_key(user_id)
        await self.redis.delete(cart_key)
        return {"user_id": user_id, "items": [], "total": 0.0}

# Singleton
cart_service = CartService()

