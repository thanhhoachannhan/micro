"""Order models"""

from sqlalchemy import Column, String, Numeric, DateTime, Integer, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from database import Base

class Order(Base):
    """Order model"""
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String(50), unique=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    
    status = Column(String(50), nullable=False, default="PENDING")
    # PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED
    # or CANCELLED, FAILED
    
    subtotal = Column(Numeric(10, 2), nullable=False)
    total = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    
    shipping_address = Column(JSON)
    payment_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    saga_state = relationship("OrderSagaState", back_populates="order", uselist=False)


class OrderItem(Base):
    """Order item"""
    __tablename__ = "order_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"))
    
    product_id = Column(UUID(as_uuid=True), nullable=False)
    product_name = Column(String(500))
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total = Column(Numeric(10, 2), nullable=False)
    
    # Relationships
    order = relationship("Order", back_populates="items")


class OrderSagaState(Base):
    """Saga state tracking"""
    __tablename__ = "order_saga_states"
    
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), primary_key=True)
    saga_status = Column(String(50), nullable=False, default="STARTED")
    # STARTED → INVENTORY_RESERVED → PAYMENT_COMPLETED → COMPLETED
    # or COMPENSATING → FAILED
    
    current_step = Column(String(50))
    steps_completed = Column(JSON, default=list)
    error_message = Column(String)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order = relationship("Order", back_populates="saga_state")

