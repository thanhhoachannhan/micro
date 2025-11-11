"""
Inventory Service - Async RabbitMQ Event Consumer (aio-pika)
"""

import aio_pika
import json
import logging

logger = logging.getLogger(__name__)


class AsyncInventoryEventConsumer:
    """Async consume order events from RabbitMQ"""
    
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
                name='inventory.order_events',
                durable=True
            )
            
            # Bind queue to exchange
            await queue.bind(exchange, routing_key='order.created')
            
            logger.info(f"✅ Connected to RabbitMQ (async)")
            logger.info(f"📬 Listening on queue: inventory.order_events")
            
            # Start consuming
            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process():
                        await self.handle_order_created(message.body)
                        
        except Exception as e:
            logger.error(f"❌ Consumer error: {e}")
            raise
    
    async def handle_order_created(self, body: bytes):
        """Handle order.created event"""
        try:
            event = json.loads(body.decode())
            order_data = event.get('data', {})
            order_id = order_data.get('order_id')
            order_number = order_data.get('order_number')
            
            logger.info(f"🐰 Received order.created event: {order_number} (ID: {order_id})")
            
            # Process event (analytics, logging, etc.)
            items_count = len(order_data.get('items', []))
            total = order_data.get('total', 0)
            logger.info(f"   Order has {items_count} items, total: ${total}")
            
            # Could update analytics, send notifications, etc.
            logger.info(f"✅ Event processed successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to process order.created event: {e}")
            raise  # Will be requeued
    
    async def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
            logger.info("RabbitMQ consumer stopped")

