"""
RabbitMQ Event Publisher

Provides reliable event publishing to RabbitMQ exchanges.
"""

import pika
import json
from typing import Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class EventPublisher:
    """
    RabbitMQ event publisher
    
    Usage:
        publisher = EventPublisher(host="localhost", port=5672)
        publisher.declare_exchange("order.events", "topic")
        publisher.publish("order.events", "order.created", {"order_id": "123"})
        publisher.close()
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "rabbitmq",
        password: str = "rabbitmq123",
        virtual_host: str = "/"
    ):
        self.host = host
        self.port = port
        self.credentials = pika.PlainCredentials(username, password)
        self.virtual_host = virtual_host
        self.connection = None
        self.channel = None
        self._connect()
    
    def _connect(self):
        """Establish connection to RabbitMQ"""
        try:
            parameters = pika.ConnectionParameters(
                host=self.host,
                port=self.port,
                virtual_host=self.virtual_host,
                credentials=self.credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def declare_exchange(
        self,
        exchange_name: str,
        exchange_type: str = "topic",
        durable: bool = True
    ):
        """
        Declare an exchange
        
        Args:
            exchange_name: Name of the exchange
            exchange_type: Type (direct, topic, fanout, headers)
            durable: Survive broker restart
        """
        try:
            self.channel.exchange_declare(
                exchange=exchange_name,
                exchange_type=exchange_type,
                durable=durable
            )
            logger.info(f"Exchange '{exchange_name}' declared (type: {exchange_type})")
        except Exception as e:
            logger.error(f"Failed to declare exchange '{exchange_name}': {e}")
            raise
    
    def publish(
        self,
        exchange: str,
        routing_key: str,
        event: Any,
        priority: int = 0
    ):
        """
        Publish an event
        
        Args:
            exchange: Exchange name
            routing_key: Routing key (e.g., "order.created")
            event: Event data (will be JSON serialized)
            priority: Message priority (0-9)
        """
        try:
            # Ensure connection is alive
            if self.connection.is_closed:
                self._connect()
            
            # Serialize event
            if isinstance(event, dict):
                # Add metadata if not present
                if "timestamp" not in event:
                    event["timestamp"] = datetime.utcnow().isoformat()
                message = json.dumps(event, default=str)
            else:
                message = json.dumps(event.dict() if hasattr(event, 'dict') else event, default=str)
            
            # Publish with properties
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key,
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent
                    content_type="application/json",
                    priority=priority,
                    timestamp=int(datetime.utcnow().timestamp())
                )
            )
            
            logger.debug(f"Published event to {exchange}/{routing_key}")
        
        except Exception as e:
            logger.error(f"Failed to publish event to {exchange}/{routing_key}: {e}")
            raise
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("RabbitMQ connection closed")


# Singleton instance (will be initialized by each service)
publisher: Optional[EventPublisher] = None


def init_publisher(
    host: str = "localhost",
    port: int = 5672,
    username: str = "rabbitmq",
    password: str = "rabbitmq123"
) -> EventPublisher:
    """Initialize global event publisher"""
    global publisher
    publisher = EventPublisher(host=host, port=port, username=username, password=password)
    return publisher
