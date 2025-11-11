"""
Inventory Service - RabbitMQ Event Consumer
"""

import pika
import json
import logging
import asyncio
from sqlalchemy import select
from database import AsyncSessionLocal
from models.inventory import InventoryItem

logger = logging.getLogger(__name__)


class InventoryEventConsumer:
    """Consume order events from RabbitMQ"""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "rabbitmq",
        password: str = "rabbitmq123"
    ):
        self.host = host
        self.port = port
        self.credentials = pika.PlainCredentials(username, password)
        self.connection = None
        self.channel = None
    
    def connect(self):
        """Establish connection to RabbitMQ"""
        try:
            parameters = pika.ConnectionParameters(
                host=self.host,
                port=self.port,
                credentials=self.credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            
            # Declare exchange
            self.channel.exchange_declare(
                exchange='order.events',
                exchange_type='topic',
                durable=True
            )
            
            # Declare queue
            queue_name = 'inventory.order_events'
            self.channel.queue_declare(queue=queue_name, durable=True)
            
            # Bind queue to exchange
            self.channel.queue_bind(
                exchange='order.events',
                queue=queue_name,
                routing_key='order.created'
            )
            
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
            logger.info(f"Listening on queue: {queue_name}")
            
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def handle_order_created(self, ch, method, properties, body):
        """Handle order.created event"""
        try:
            event = json.loads(body)
            logger.info(f"Received order.created event: {event.get('data', {}).get('order_id')}")
            
            # Process event (could update inventory analytics, etc.)
            order_data = event.get('data', {})
            logger.info(f"Order {order_data.get('order_number')} has {len(order_data.get('items', []))} items")
            
            # Acknowledge message
            ch.basic_ack(delivery_tag=method.delivery_tag)
            logger.info("Event processed successfully")
            
        except Exception as e:
            logger.error(f"Failed to process order.created event: {e}")
            # Negative acknowledge - requeue
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    
    def start_consuming(self):
        """Start consuming events"""
        try:
            self.connect()
            
            self.channel.basic_qos(prefetch_count=1)
            self.channel.basic_consume(
                queue='inventory.order_events',
                on_message_callback=self.handle_order_created
            )
            
            logger.info("Started consuming order events")
            self.channel.start_consuming()
            
        except KeyboardInterrupt:
            logger.info("Stopping consumer...")
            self.stop_consuming()
        except Exception as e:
            logger.error(f"Consumer error: {e}")
            raise
    
    def stop_consuming(self):
        """Stop consuming"""
        if self.channel:
            self.channel.stop_consuming()
        if self.connection and not self.connection.is_closed:
            self.connection.close()
        logger.info("Consumer stopped")

