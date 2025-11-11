"""
Notification Service - RabbitMQ Event Consumer
"""

import pika
import json
import logging

logger = logging.getLogger(__name__)


class NotificationEventConsumer:
    """Consume order events and send notifications"""
    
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
            queue_name = 'notification.order_events'
            self.channel.queue_declare(queue=queue_name, durable=True)
            
            # Bind to multiple routing keys
            self.channel.queue_bind(
                exchange='order.events',
                queue=queue_name,
                routing_key='order.created'
            )
            self.channel.queue_bind(
                exchange='order.events',
                queue=queue_name,
                routing_key='order.confirmed'
            )
            
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
            logger.info(f"Listening on queue: {queue_name}")
            
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def handle_order_event(self, ch, method, properties, body):
        """Handle order events"""
        try:
            event = json.loads(body)
            event_type = event.get('event_type')
            order_data = event.get('data', {})
            
            logger.info(f"Received {event_type} event for order {order_data.get('order_number')}")
            
            # Send notification based on event type
            if event_type == 'order.created':
                self._send_order_created_notification(order_data)
            elif event_type == 'order.confirmed':
                self._send_order_confirmed_notification(order_data)
            
            # Acknowledge message
            ch.basic_ack(delivery_tag=method.delivery_tag)
            logger.info(f"Notification sent for {event_type}")
            
        except Exception as e:
            logger.error(f"Failed to process event: {e}")
            # Negative acknowledge - requeue
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    
    def _send_order_created_notification(self, order_data: dict):
        """Send order created notification (mock)"""
        order_number = order_data.get('order_number')
        user_id = order_data.get('user_id')
        total = order_data.get('total', 0)
        
        # In production: Send email/SMS via external service
        logger.info(f"📧 MOCK EMAIL: Order {order_number} created for user {user_id}. Total: ${total}")
        logger.info(f"   Subject: Your order {order_number} has been received")
        logger.info(f"   Body: Thank you for your order! We are processing it now.")
    
    def _send_order_confirmed_notification(self, order_data: dict):
        """Send order confirmed notification (mock)"""
        order_number = order_data.get('order_number')
        user_id = order_data.get('user_id')
        
        logger.info(f"📧 MOCK EMAIL: Order {order_number} confirmed for user {user_id}")
        logger.info(f"   Subject: Your order {order_number} is confirmed!")
        logger.info(f"   Body: Your payment was successful. We will ship your order soon.")
    
    def start_consuming(self):
        """Start consuming events"""
        try:
            self.connect()
            
            self.channel.basic_qos(prefetch_count=1)
            self.channel.basic_consume(
                queue='notification.order_events',
                on_message_callback=self.handle_order_event
            )
            
            logger.info("Started consuming order events for notifications")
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

