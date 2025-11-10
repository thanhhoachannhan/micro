"""Order schemas"""

from pydantic import BaseModel
from typing import List, Dict
from decimal import Decimal

class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int
    unit_price: Decimal

class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    shipping_address: Dict[str, str]
    payment_method: str

class OrderItemResponse(BaseModel):
    id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: Decimal
    total: Decimal
    
    class Config:
        from_attributes = True

class OrderResponse(BaseModel):
    id: str
    order_number: str
    user_id: str
    status: str
    subtotal: Decimal
    total: Decimal
    items: List[OrderItemResponse] = []
    
    class Config:
        from_attributes = True

