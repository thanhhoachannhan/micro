from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from database import get_db
from models.inventory import InventoryItem
import uuid

router = APIRouter()

class InventoryResponse(BaseModel):
    product_id: str
    quantity: int
    reserved: int
    available: int

class ReserveRequest(BaseModel):
    quantity: int

@router.get("/{product_id}", response_model=InventoryResponse)
async def get_inventory(product_id: str, db: AsyncSession = Depends(get_db)):
    """Get inventory for product"""
    stmt = select(InventoryItem).where(InventoryItem.product_id == product_id)
    result = await db.execute(stmt)
    item = result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(404, "Product not found in inventory")
    
    return InventoryResponse(
        product_id=str(item.product_id),
        quantity=item.quantity,
        reserved=item.reserved,
        available=item.quantity - item.reserved
    )

@router.put("/{product_id}/reserve", response_model=InventoryResponse)
async def reserve_stock(product_id: str, data: ReserveRequest, db: AsyncSession = Depends(get_db)):
    """Reserve stock"""
    stmt = select(InventoryItem).where(InventoryItem.product_id == product_id)
    result = await db.execute(stmt)
    item = result.scalar_one_or_none()
    
    if not item:
        # Create if not exists
        item = InventoryItem(product_id=product_id, quantity=100, reserved=0)
        db.add(item)
    
    available = item.quantity - item.reserved
    if available < data.quantity:
        raise HTTPException(400, f"Insufficient stock. Available: {available}")
    
    item.reserved += data.quantity
    await db.commit()
    await db.refresh(item)
    
    return InventoryResponse(
        product_id=str(item.product_id),
        quantity=item.quantity,
        reserved=item.reserved,
        available=item.quantity - item.reserved
    )

@router.put("/{product_id}/release", response_model=InventoryResponse)
async def release_stock(product_id: str, data: ReserveRequest, db: AsyncSession = Depends(get_db)):
    """Release reserved stock"""
    stmt = select(InventoryItem).where(InventoryItem.product_id == product_id)
    result = await db.execute(stmt)
    item = result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(404, "Product not found in inventory")
    
    item.reserved = max(0, item.reserved - data.quantity)
    await db.commit()
    await db.refresh(item)
    
    return InventoryResponse(
        product_id=str(item.product_id),
        quantity=item.quantity,
        reserved=item.reserved,
        available=item.quantity - item.reserved
    )

