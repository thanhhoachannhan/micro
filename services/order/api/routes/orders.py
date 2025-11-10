"""Order routes"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from database import get_db
from models.order import Order, OrderItem, OrderSagaState
from schemas.order import OrderCreate, OrderResponse, OrderItemResponse
import logging
from decimal import Decimal
import time

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", response_model=OrderResponse, status_code=201)
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db)):
    """Create order (simplified - full Saga in production)"""
    # Calculate totals
    subtotal = sum(item.quantity * item.unit_price for item in data.items)
    total = subtotal
    
    # Generate order number
    order_number = f"ORD-{int(time.time())}"
    
    # Create order
    order = Order(
        order_number=order_number,
        user_id="00000000-0000-0000-0000-000000000001",  # Mock user
        status="PENDING",
        subtotal=subtotal,
        total=total,
        shipping_address=data.shipping_address,
        payment_method=data.payment_method
    )
    
    db.add(order)
    await db.flush()
    
    # Add items
    for item_data in data.items:
        item = OrderItem(
            order_id=order.id,
            product_id=item_data.product_id,
            product_name=f"Product {item_data.product_id}",
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            total=item_data.quantity * item_data.unit_price
        )
        db.add(item)
    
    # Create saga state
    saga = OrderSagaState(
        order_id=order.id,
        saga_status="STARTED",
        current_step="order_created",
        steps_completed=["order_created"]
    )
    db.add(saga)
    
    await db.commit()
    await db.refresh(order)
    
    logger.info(f"Order created: {order.id}")
    
    # Load items
    stmt = select(OrderItem).where(OrderItem.order_id == order.id)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return OrderResponse(
        id=str(order.id),
        order_number=order.order_number,
        user_id=str(order.user_id),
        status=order.status,
        subtotal=order.subtotal,
        total=order.total,
        items=[OrderItemResponse(
            id=str(i.id), product_id=str(i.product_id),
            product_name=i.product_name, quantity=i.quantity,
            unit_price=i.unit_price, total=i.total
        ) for i in items]
    )

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(order_id: str, db: AsyncSession = Depends(get_db)):
    """Get order"""
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(404, "Order not found")
    
    stmt = select(OrderItem).where(OrderItem.order_id == order.id)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return OrderResponse(
        id=str(order.id), order_number=order.order_number,
        user_id=str(order.user_id), status=order.status,
        subtotal=order.subtotal, total=order.total,
        items=[OrderItemResponse(
            id=str(i.id), product_id=str(i.product_id),
            product_name=i.product_name, quantity=i.quantity,
            unit_price=i.unit_price, total=i.total
        ) for i in items]
    )

@router.get("/", response_model=List[OrderResponse])
async def list_orders(db: AsyncSession = Depends(get_db)):
    """List orders"""
    stmt = select(Order).limit(50)
    result = await db.execute(stmt)
    orders = result.scalars().all()
    
    return [OrderResponse(
        id=str(o.id), order_number=o.order_number,
        user_id=str(o.user_id), status=o.status,
        subtotal=o.subtotal, total=o.total, items=[]
    ) for o in orders]

