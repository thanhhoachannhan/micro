"""
Tests for Redis Client
"""

import pytest
from common.cache.redis_client import RedisClient


@pytest.mark.asyncio
async def test_redis_set_get():
    """Test Redis set and get operations"""
    client = RedisClient(host="localhost", port=6379, password="redispass123")
    
    # Set value
    success = await client.set("test:key", {"data": "value"}, ttl=60)
    assert success is True
    
    # Get value
    value = await client.get("test:key")
    assert value == {"data": "value"}
    
    # Cleanup
    await client.delete("test:key")
    await client.aclose()


@pytest.mark.asyncio
async def test_redis_delete():
    """Test Redis delete operation"""
    client = RedisClient(host="localhost", port=6379, password="redispass123")
    
    # Set and delete
    await client.set("test:delete", "value")
    await client.delete("test:delete")
    
    # Verify deleted
    value = await client.get("test:delete")
    assert value is None
    
    await client.aclose()


@pytest.mark.asyncio
async def test_redis_exists():
    """Test Redis exists check"""
    client = RedisClient(host="localhost", port=6379, password="redispass123")
    
    # Set value
    await client.set("test:exists", "value")
    
    # Check exists
    exists = await client.exists("test:exists")
    assert exists is True
    
    # Check non-existent
    exists = await client.exists("test:nonexistent")
    assert exists is False
    
    # Cleanup
    await client.delete("test:exists")
    await client.aclose()


@pytest.mark.asyncio
async def test_redis_incr():
    """Test Redis increment operation"""
    client = RedisClient(host="localhost", port=6379, password="redispass123")
    
    # Increment
    count = await client.incr("test:counter")
    assert count == 1
    
    count = await client.incr("test:counter")
    assert count == 2
    
    # Cleanup
    await client.delete("test:counter")
    await client.aclose()

