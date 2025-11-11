from sqlalchemy import Column, String, Numeric, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from database import Base

class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(String, nullable=False)  # Changed to String to accept any format
    transaction_id = Column(String, unique=True, nullable=True)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    status = Column(String(50), default="PENDING")  # PENDING, COMPLETED, FAILED
    payment_method = Column(String(50))
    gateway_response = Column(JSON, nullable=True)  # Store gateway response
    created_at = Column(DateTime, default=datetime.utcnow)

