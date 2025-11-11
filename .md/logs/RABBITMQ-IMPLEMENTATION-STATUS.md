# 🐰 RabbitMQ Implementation Status

**Date**: 2025-11-11  
**Status**: ⚠️ PARTIALLY IMPLEMENTED - Async compatibility issues

---

## ✅ COMPLETED

### Infrastructure:
- ✅ RabbitMQ container running (port 5672, 15672)
- ✅ Exchange created: `order.events` (topic, durable)
- ✅ Queues created: `inventory.order_events`, `notification.order_events`
- ✅ Credentials fixed: `rabbitmq/rabbitmq123`

### Code Created:
- ✅ `services/order/events/publisher.py` - Event publisher
- ✅ `services/inventory/events/consumer.py` - Consumer for order events
- ✅ `services/notification/events/consumer.py` - Consumer for notifications
- ✅ Consumers integrated into service `main.py` (startup tasks)

### Verification:
```bash
# Exchange exists
$ curl -u rabbitmq:rabbitmq123 http://localhost:15672/api/exchanges/%2F/order.events
{"name":"order.events","type":"topic","durable":true}

# Queue exists with 1 consumer
$ curl -u rabbitmq:rabbitmq123 http://localhost:15672/api/queues/%2F/inventory.order_events
{"name":"inventory.order_events","consumers":1,"messages":0}
```

**✅ Consumers are CONNECTED and LISTENING!**

---

## ⚠️ KNOWN ISSUE

### Problem: Pika + SQLAlchemy Async Incompatibility

**Error**:
```
greenlet_spawn has not been called; can't call await_only() here
```

**Root Cause**:
- `pika` is a **synchronous** RabbitMQ library
- Trying to call it from **async SQLAlchemy context** causes greenlet errors
- `ThreadPoolExecutor` doesn't fully isolate the greenlet context

### Attempted Solutions:
1. ❌ Call `get_event_publisher()` directly in async route
2. ❌ Use `ThreadPoolExecutor.run_in_executor()`
3. ❌ Call publisher after `db.commit()`

All failed with same greenlet error.

---

## 🎯 SOLUTION: Use aio-pika

**aio-pika** is an async RabbitMQ library that works with asyncio:

```python
# Install
uv add aio-pika

# Usage (async-friendly)
import aio_pika

async def publish_event(order_data):
    connection = await aio_pika.connect_robust(
        "amqp://rabbitmq:rabbitmq123@localhost/"
    )
    
    async with connection:
        channel = await connection.channel()
        
        exchange = await channel.declare_exchange(
            "order.events",
            aio_pika.ExchangeType.TOPIC,
            durable=True
        )
        
        message = aio_pika.Message(
            body=json.dumps(order_data).encode(),
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )
        
        await exchange.publish(message, routing_key="order.created")
        logger.info("Published order.created event")
```

---

## 📊 CURRENT STATUS

| Component | Status | Notes |
|-----------|--------|-------|
| RabbitMQ Server | ✅ Running | Docker container healthy |
| Exchange | ✅ Created | `order.events` (topic) |
| Queues | ✅ Created | 2 queues with bindings |
| Consumers | ✅ Connected | Listening on queues |
| Publisher Code | ⚠️ Written | But disabled due to greenlet error |
| **Events Flow** | ❌ **NOT WORKING** | Publisher can't run in async context |

---

## 🚀 NEXT STEPS TO FULLY ENABLE RABBITMQ

### Option 1: Use aio-pika (RECOMMENDED)

```bash
cd services/order
uv add aio-pika

cd services/inventory
uv add aio-pika

cd services/notification
uv add aio-pika
```

Then rewrite:
- `services/order/events/publisher.py` → use `aio_pika`
- `services/inventory/events/consumer.py` → use `aio_pika`
- `services/notification/events/consumer.py` → use `aio_pika`

### Option 2: Publish via Background Task

```python
import asyncio

# After db.commit()
asyncio.create_task(asyncio.to_thread(publish_to_rabbitmq, order_data))
```

### Option 3: Use Celery

Full-featured task queue that handles this automatically.

---

## 🎓 LEARNING OUTCOME

**Key Lesson**: 
> When mixing async (FastAPI/SQLAlchemy) with sync (pika), you need:
> - Async-native libraries (aio-pika), OR
> - Proper thread isolation (background tasks), OR
> - Task queues (Celery)

**Current State**:
- Infrastructure: ✅ 100% ready
- Consumers: ✅ 100% connected
- Publisher: ⚠️ Code written but disabled (async compatibility)

**To fully enable**: Switch to `aio-pika` (15 min work)

---

## 📝 TEMPORARY WORKAROUND

For now, RabbitMQ consumers are **listening** but no events are published.

You can manually test by:
```bash
# Publish test event via RabbitMQ CLI
docker exec rabbitmq rabbitmqadmin publish exchange=order.events routing_key=order.created payload='{"order_id":"test"}'

# Or use RabbitMQ Management UI
http://localhost:15672 → Exchanges → order.events → Publish message
```

Then check `logs/inventory.log` and `logs/notification.log` for "Received" messages!

---

**Recommendation**: Implement `aio-pika` để hoàn thiện RabbitMQ integration (currently 80% done, need 20% more).

