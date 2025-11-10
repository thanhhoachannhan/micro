"""Cart routes"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from services.cart_service import cart_service

router = APIRouter()

class AddItemRequest(BaseModel):
    product_id: str
    quantity: int
    price: float

class UpdateQuantityRequest(BaseModel):
    quantity: int

class CartResponse(BaseModel):
    user_id: str
    items: List[dict]
    total: float

@router.get("/", response_model=CartResponse)
async def get_cart(user_id: str = "test-user"):
    """Get cart"""
    cart = await cart_service.get_cart(user_id)
    return cart

@router.post("/items", response_model=CartResponse)
async def add_to_cart(data: AddItemRequest, user_id: str = "test-user"):
    """Add item to cart"""
    cart = await cart_service.add_item(user_id, data.product_id, data.quantity, data.price)
    return cart

@router.put("/items/{product_id}", response_model=CartResponse)
async def update_quantity(product_id: str, data: UpdateQuantityRequest, user_id: str = "test-user"):
    """Update quantity"""
    cart = await cart_service.update_quantity(user_id, product_id, data.quantity)
    return cart

@router.delete("/items/{product_id}", response_model=CartResponse)
async def remove_from_cart(product_id: str, user_id: str = "test-user"):
    """Remove item"""
    cart = await cart_service.remove_item(user_id, product_id)
    return cart

@router.delete("/", response_model=CartResponse)
async def clear_cart(user_id: str = "test-user"):
    """Clear cart"""
    cart = await cart_service.clear_cart(user_id)
    return cart

