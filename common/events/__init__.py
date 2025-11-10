"""Event schemas module"""
from .schemas import (
    BaseEvent,
    OrderCreatedEvent,
    OrderCancelledEvent,
    PaymentCompletedEvent,
    PaymentFailedEvent,
    InventoryReservedEvent,
    UserRegisteredEvent,
)

__all__ = [
    "BaseEvent",
    "OrderCreatedEvent",
    "OrderCancelledEvent",
    "PaymentCompletedEvent",
    "PaymentFailedEvent",
    "InventoryReservedEvent",
    "UserRegisteredEvent",
]
