"""
Order Service - Async RabbitMQ Event Publisher (aio-pika)
"""

import aio_pika
import json
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class AsyncOrderEventPublisher:
    """Async publish order events to RabbitMQ"""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "rabbitmq",
        password: str = "rabbitmq123"
    ):
        self.url = f"amqp://{username}:{password}@{host}:{port}/"
        self.connection: Optional[aio_pika.Connection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.exchange: Optional[aio_pika.Exchange] = None
    
    async def connect(self):
        """Establish async connection to RabbitMQ"""
        try:
            self.connection = await aio_pika.connect_robust(self.url)
            self.channel = await self.connection.channel()
            
            # Declare exchange
            self.exchange = await self.channel.declare_exchange(
                name='order.events',
                type=aio_pika.ExchangeType.TOPIC,
                durable=True
            )
            
            logger.info(f"✅ Connected to RabbitMQ (async)")
        except Exception as e:
            logger.error(f"❌ Failed to connect to RabbitMQ: {e}")
            raise
    
    async def publish_order_created(self, order_data: dict):
        """Publish order.created event"""
        try:
            if not self.connection or self.connection.is_closed:
                await self.connect()
            
            event = {
                "event_type": "order.created",
                "timestamp": datetime.utcnow().isoformat(),
                "data": order_data
            }
            
            message = aio_pika.Message(
                body=json.dumps(event, default=str).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                content_type='application/json'
            )
            
            await self.exchange.publish(
                message,
                routing_key='order.created'
            )
            
            logger.info(f"🐰 Published order.created event for order {order_data.get('order_id')}")
            
        except Exception as e:
            logger.error(f"❌ Failed to publish order.created event: {e}")
            # Don't raise - event publishing shouldn't break order creation
    
    async def publish_order_confirmed(self, order_data: dict):
        """Publish order.confirmed event"""
        try:
            if not self.connection or self.connection.is_closed:
                await self.connect()
            
            event = {
                "event_type": "order.confirmed",
                "timestamp": datetime.utcnow().isoformat(),
                "data": order_data
            }
            
            message = aio_pika.Message(
                body=json.dumps(event, default=str).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                content_type='application/json'
            )
            
            await self.exchange.publish(
                message,
                routing_key='order.confirmed'
            )
            
            logger.info(f"🐰 Published order.confirmed event for order {order_data.get('order_id')}")
            
        except Exception as e:
            logger.error(f"❌ Failed to publish order.confirmed event: {e}")
    
    async def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
            logger.info("RabbitMQ connection closed")


# Singleton instance
_publisher: Optional[AsyncOrderEventPublisher] = None


async def get_async_event_publisher():
    """Get singleton async event publisher"""
    global _publisher
    if _publisher is None:
        _publisher = AsyncOrderEventPublisher()
        await _publisher.connect()
    return _publisher

