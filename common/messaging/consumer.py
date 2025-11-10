"""
RabbitMQ Event Consumer

Provides event consumption from RabbitMQ queues.
"""

import pika
import json
from typing import Callable, Dict
import logging
import traceback

logger = logging.getLogger(__name__)


class EventConsumer:
    """
    RabbitMQ event consumer
    
    Usage:
        consumer = EventConsumer(queue_name="order.events.queue")
        consumer.declare_queue("order.events.queue", "order.events", ["order.created", "order.cancelled"])
        consumer.register_handler("order.created", handle_order_created)
        consumer.start_consuming()
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "rabbitmq",
        password: str = "rabbitmq123",
        queue_name: str = None,
        prefetch_count: int = 10
    ):
        self.host = host
        self.port = port
        self.credentials = pika.PlainCredentials(username, password)
        self.queue_name = queue_name
        self.prefetch_count = prefetch_count
        self.connection = None
        self.channel = None
        self.handlers: Dict[str, Callable] = {}
    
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
            self.channel.basic_qos(prefetch_count=self.prefetch_count)
            logger.info("Consumer connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def declare_queue(
        self,
        queue_name: str,
        exchange: str,
        routing_keys: list,
        exchange_type: str = "topic",
        durable: bool = True
    ):
        """
        Declare queue and bind to exchange
        
        Args:
            queue_name: Name of the queue
            exchange: Exchange name
            routing_keys: List of routing keys to bind
            exchange_type: Exchange type
            durable: Survive broker restart
        """
        try:
            # Declare exchange
            self.channel.exchange_declare(
                exchange=exchange,
                exchange_type=exchange_type,
                durable=durable
            )
            
            # Declare queue with DLX
            self.channel.queue_declare(
                queue=queue_name,
                durable=durable,
                arguments={
                    'x-max-priority': 10,
                    'x-message-ttl': 86400000,  # 24 hours
                    'x-dead-letter-exchange': f"{exchange}.dlx"
                }
            )
            
            # Bind queue to exchange
            for routing_key in routing_keys:
                self.channel.queue_bind(
                    exchange=exchange,
                    queue=queue_name,
                    routing_key=routing_key
                )
            
            logger.info(f"Queue '{queue_name}' declared and bound to '{exchange}'")
        except Exception as e:
            logger.error(f"Failed to declare queue '{queue_name}': {e}")
            raise
    
    def register_handler(self, event_type: str, handler: Callable):
        """
        Register a handler function for an event type
        
        Args:
            event_type: Event type (e.g., "order.created")
            handler: Handler function that takes event_data dict
        """
        self.handlers[event_type] = handler
        logger.info(f"Registered handler for event type: {event_type}")
    
    def _process_message(self, ch, method, properties, body):
        """Process incoming message"""
        try:
            # Parse event
            event_data = json.loads(body)
            event_type = event_data.get("event_type")
            
            logger.info(f"Received event: {event_type}")
            
            # Find handler
            if event_type in self.handlers:
                handler = self.handlers[event_type]
                
                # Call handler
                handler(event_data)
                
                # Acknowledge message
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.debug(f"Event {event_type} processed successfully")
            else:
                logger.warning(f"No handler found for event type: {event_type}")
                # Ack anyway to avoid requeue
                ch.basic_ack(delivery_tag=method.delivery_tag)
        
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in message: {e}")
            # Reject and don't requeue (send to DLQ)
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        
        except Exception as e:
            logger.error(f"Error processing message: {e}\n{traceback.format_exc()}")
            # Negative ack and requeue
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    
    def start_consuming(self):
        """Start consuming messages"""
        self._connect()
        
        logger.info(f"Starting to consume from queue: {self.queue_name}")
        self.channel.basic_consume(
            queue=self.queue_name,
            on_message_callback=self._process_message,
            auto_ack=False
        )
        
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            logger.info("Stopping consumer...")
            self.channel.stop_consuming()
        finally:
            self.close()
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("Consumer connection closed")
