"""
Notification Service - Async RabbitMQ Event Consumer (aio-pika)
"""

import aio_pika
import json
import logging

logger = logging.getLogger(__name__)


class AsyncNotificationEventConsumer:
    """Async consume order events and send notifications"""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "rabbitmq",
        password: str = "rabbitmq123"
    ):
        self.url = f"amqp://{username}:{password}@{host}:{port}/"
        self.connection = None
    
    async def start_consuming(self):
        """Start consuming events"""
        try:
            # Connect
            self.connection = await aio_pika.connect_robust(self.url)
            channel = await self.connection.channel()
            await channel.set_qos(prefetch_count=1)
            
            # Declare exchange
            exchange = await channel.declare_exchange(
                name='order.events',
                type=aio_pika.ExchangeType.TOPIC,
                durable=True
            )
            
            # Declare queue
            queue = await channel.declare_queue(
                name='notification.order_events',
                durable=True
            )
            
            # Bind to multiple routing keys
            await queue.bind(exchange, routing_key='order.created')
            await queue.bind(exchange, routing_key='order.confirmed')
            
            logger.info(f"✅ Connected to RabbitMQ (async)")
            logger.info(f"📬 Listening on queue: notification.order_events")
            
            # Start consuming
            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process():
                        await self.handle_order_event(message.body)
                        
        except Exception as e:
            logger.error(f"❌ Consumer error: {e}")
            raise
    
    async def handle_order_event(self, body: bytes):
        """Handle order events"""
        try:
            event = json.loads(body.decode())
            event_type = event.get('event_type')
            order_data = event.get('data', {})
            
            logger.info(f"🐰 Received {event_type} event")
            
            # Send notification based on event type
            if event_type == 'order.created':
                await self._send_order_created_notification(order_data)
            elif event_type == 'order.confirmed':
                await self._send_order_confirmed_notification(order_data)
            
            logger.info(f"✅ Notification sent for {event_type}")
            
        except Exception as e:
            logger.error(f"❌ Failed to process event: {e}")
            raise  # Will be requeued
    
    async def _send_order_created_notification(self, order_data: dict):
        """Send order created notification (mock)"""
        order_number = order_data.get('order_number')
        user_id = order_data.get('user_id')
        total = order_data.get('total', 0)
        
        # In production: Send email/SMS via external service
        logger.info(f"📧 MOCK EMAIL: Order {order_number} created for user {user_id}")
        logger.info(f"   Subject: Your order {order_number} has been received")
        logger.info(f"   Total: ${total}")
        logger.info(f"   Body: Thank you! We are processing your order.")
    
    async def _send_order_confirmed_notification(self, order_data: dict):
        """Send order confirmed notification (mock)"""
        order_number = order_data.get('order_number')
        user_id = order_data.get('user_id')
        
        logger.info(f"📧 MOCK EMAIL: Order {order_number} confirmed!")
        logger.info(f"   Subject: Payment successful for order {order_number}")
        logger.info(f"   Body: Your order is confirmed. We will ship it soon!")
    
    async def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
            logger.info("RabbitMQ consumer stopped")

