"""Product schemas"""

from pydantic import BaseModel
from typing import Optional
from decimal import Decimal

class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    sku: str
    price: Decimal
    category_id: Optional[str] = None
    stock: int = 0

class ProductResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    sku: str
    price: Decimal
    stock: int
    is_active: bool
    image_url: Optional[str]
    
    class Config:
        from_attributes = True

class CategoryCreate(BaseModel):
    name: str
    slug: str

class CategoryResponse(BaseModel):
    id: str
    name: str
    slug: str
    
    class Config:
        from_attributes = True

