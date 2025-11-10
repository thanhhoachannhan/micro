"""
Event Schemas

Pydantic models for events exchanged between microservices.
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any, Dict, Optional, List
import uuid


class BaseEvent(BaseModel):
    """Base event schema with common fields"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"
    trace_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ==================== User Events ====================

class UserRegisteredEvent(BaseEvent):
    """User registration event"""
    event_type: str = "user.registered"
    user_id: str
    email: str
    username: str


class UserProfileUpdatedEvent(BaseEvent):
    """User profile update event"""
    event_type: str = "user.profile.updated"
    user_id: str
    changes: Dict[str, Any]


# ==================== Order Events ====================

class OrderCreatedEvent(BaseEvent):
    """Order creation event"""
    event_type: str = "order.created"
    order_id: str
    user_id: str
    total: float
    currency: str = "USD"
    items: List[Dict[str, Any]]
    shipping_address: Dict[str, str]


class OrderCancelledEvent(BaseEvent):
    """Order cancellation event"""
    event_type: str = "order.cancelled"
    order_id: str
    user_id: str
    reason: Optional[str] = None


class OrderConfirmedEvent(BaseEvent):
    """Order confirmation event"""
    event_type: str = "order.confirmed"
    order_id: str
    user_id: str


class OrderShippedEvent(BaseEvent):
    """Order shipped event"""
    event_type: str = "order.shipped"
    order_id: str
    tracking_number: str
    carrier: str


class OrderDeliveredEvent(BaseEvent):
    """Order delivery event"""
    event_type: str = "order.delivered"
    order_id: str
    delivered_at: datetime


# ==================== Payment Events ====================

class PaymentCompletedEvent(BaseEvent):
    """Payment completion event"""
    event_type: str = "payment.completed"
    payment_id: str
    order_id: str
    amount: float
    currency: str = "USD"
    payment_method: str


class PaymentFailedEvent(BaseEvent):
    """Payment failure event"""
    event_type: str = "payment.failed"
    payment_id: str
    order_id: str
    amount: float
    reason: str
    error_code: Optional[str] = None


class PaymentRefundedEvent(BaseEvent):
    """Payment refund event"""
    event_type: str = "payment.refunded"
    payment_id: str
    refund_id: str
    order_id: str
    amount: float


# ==================== Inventory Events ====================

class InventoryReservedEvent(BaseEvent):
    """Inventory reservation event"""
    event_type: str = "inventory.reserved"
    order_id: str
    reservation_id: str
    items: List[Dict[str, Any]]


class InventoryReleasedEvent(BaseEvent):
    """Inventory release event"""
    event_type: str = "inventory.released"
    order_id: str
    reservation_id: str


class InventoryLowStockEvent(BaseEvent):
    """Low stock alert event"""
    event_type: str = "inventory.low_stock"
    product_id: str
    current_stock: int
    threshold: int


# ==================== Product Events ====================

class ProductCreatedEvent(BaseEvent):
    """Product creation event"""
    event_type: str = "product.created"
    product_id: str
    seller_id: str
    name: str
    price: float


class ProductUpdatedEvent(BaseEvent):
    """Product update event"""
    event_type: str = "product.updated"
    product_id: str
    changes: Dict[str, Any]


class ProductDeletedEvent(BaseEvent):
    """Product deletion event"""
    event_type: str = "product.deleted"
    product_id: str


class ProductPriceChangedEvent(BaseEvent):
    """Product price change event"""
    event_type: str = "product.price.changed"
    product_id: str
    old_price: float
    new_price: float


# ==================== Notification Events ====================

class SendEmailEvent(BaseEvent):
    """Send email notification event"""
    event_type: str = "notification.email.send"
    to: str
    subject: str
    template: str
    data: Dict[str, Any] = Field(default_factory=dict)


class SendSMSEvent(BaseEvent):
    """Send SMS notification event"""
    event_type: str = "notification.sms.send"
    to: str
    message: str
