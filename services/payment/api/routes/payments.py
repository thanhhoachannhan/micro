from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from database import get_db
from models.payment import PaymentTransaction
import random

router = APIRouter()

class ProcessPaymentRequest(BaseModel):
    order_id: str
    amount: float
    payment_method: str

class PaymentResponse(BaseModel):
    id: str
    order_id: str
    amount: float
    status: str

@router.post("/process", response_model=PaymentResponse, status_code=201)
async def process_payment(data: ProcessPaymentRequest, db: AsyncSession = Depends(get_db)):
    """Process payment (mock)"""
    # Mock payment processing (90% success rate)
    status = "COMPLETED" if random.random() > 0.1 else "FAILED"
    
    payment = PaymentTransaction(
        order_id=data.order_id,
        amount=data.amount,
        payment_method=data.payment_method,
        status=status
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    
    return PaymentResponse(
        id=str(payment.id),
        order_id=str(payment.order_id),
        amount=float(payment.amount),
        status=payment.status
    )

@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: str, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    stmt = select(PaymentTransaction).where(PaymentTransaction.id == payment_id)
    result = await db.execute(stmt)
    payment = result.scalar_one_or_none()
    
    if not payment:
        from fastapi import HTTPException
        raise HTTPException(404, "Payment not found")
    
    return PaymentResponse(
        id=str(payment.id),
        order_id=str(payment.order_id),
        amount=float(payment.amount),
        status=payment.status
    )

