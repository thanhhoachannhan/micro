"""
Order Service - RabbitMQ Event Publisher
"""

import pika
import json
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class OrderEventPublisher:
    """Publish order events to RabbitMQ"""
    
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
        self._connect()
    
    def _connect(self):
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
            
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def publish_order_created(self, order_data: dict):
        """Publish order.created event"""
        try:
            if self.connection.is_closed:
                self._connect()
            
            event = {
                "event_type": "order.created",
                "timestamp": datetime.utcnow().isoformat(),
                "data": order_data
            }
            
            message = json.dumps(event, default=str)
            
            self.channel.basic_publish(
                exchange='order.events',
                routing_key='order.created',
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent
                    content_type='application/json'
                )
            )
            
            logger.info(f"Published order.created event for order {order_data.get('order_id')}")
            
        except Exception as e:
            logger.error(f"Failed to publish order.created event: {e}")
            # Don't raise - event publishing shouldn't break order creation
    
    def publish_order_confirmed(self, order_data: dict):
        """Publish order.confirmed event"""
        try:
            if self.connection.is_closed:
                self._connect()
            
            event = {
                "event_type": "order.confirmed",
                "timestamp": datetime.utcnow().isoformat(),
                "data": order_data
            }
            
            message = json.dumps(event, default=str)
            
            self.channel.basic_publish(
                exchange='order.events',
                routing_key='order.confirmed',
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type='application/json'
                )
            )
            
            logger.info(f"Published order.confirmed event for order {order_data.get('order_id')}")
            
        except Exception as e:
            logger.error(f"Failed to publish order.confirmed event: {e}")
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("RabbitMQ connection closed")


# Singleton instance
_publisher: Optional[OrderEventPublisher] = None


def get_event_publisher():
    """Get singleton event publisher"""
    global _publisher
    if _publisher is None:
        _publisher = OrderEventPublisher(host='localhost', port=5672)
    return _publisher

