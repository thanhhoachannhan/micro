"""
Redis Client with async support

Provides caching, session management, and rate limiting functionality.
"""

import redis.asyncio as redis
import json
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)


class RedisClient:
    """
    Async Redis client wrapper
    
    Usage:
        redis_client = RedisClient(host="localhost", port=6379)
        await redis_client.set("key", {"data": "value"}, ttl=3600)
        value = await redis_client.get("key")
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        db: int = 0,
        decode_responses: bool = True
    ):
        self.host = host
        self.port = port
        self.password = password
        self.db = db
        
        self.redis = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=decode_responses
        )
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except json.JSONDecodeError:
            # Return as string if not JSON
            return value
        except Exception as e:
            logger.error(f"Redis GET error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL (seconds)"""
        try:
            if not isinstance(value, str):
                value = json.dumps(value, default=str)
            
            await self.redis.setex(key, ttl, value)
            return True
        except Exception as e:
            logger.error(f"Redis SET error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            await self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Redis DELETE error for key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            return await self.redis.exists(key) > 0
        except Exception as e:
            logger.error(f"Redis EXISTS error for key {key}: {e}")
            return False
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment counter"""
        try:
            return await self.redis.incrby(key, amount)
        except Exception as e:
            logger.error(f"Redis INCR error for key {key}: {e}")
            return 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration on key"""
        try:
            await self.redis.expire(key, seconds)
            return True
        except Exception as e:
            logger.error(f"Redis EXPIRE error for key {key}: {e}")
            return False
    
    async def hget(self, name: str, key: str) -> Optional[Any]:
        """Get hash field"""
        try:
            value = await self.redis.hget(name, key)
            if value:
                return json.loads(value)
            return None
        except json.JSONDecodeError:
            return value
        except Exception as e:
            logger.error(f"Redis HGET error for {name}.{key}: {e}")
            return None
    
    async def hset(self, name: str, key: str, value: Any) -> bool:
        """Set hash field"""
        try:
            if not isinstance(value, str):
                value = json.dumps(value, default=str)
            
            await self.redis.hset(name, key, value)
            return True
        except Exception as e:
            logger.error(f"Redis HSET error for {name}.{key}: {e}")
            return False
    
    async def hgetall(self, name: str) -> dict:
        """Get all hash fields"""
        try:
            data = await self.redis.hgetall(name)
            result = {}
            for k, v in data.items():
                try:
                    result[k] = json.loads(v)
                except json.JSONDecodeError:
                    result[k] = v
            return result
        except Exception as e:
            logger.error(f"Redis HGETALL error for {name}: {e}")
            return {}
    
    async def close(self):
        """Close Redis connection"""
        await self.redis.aclose()
    
    # Alias for convenience
    async def aclose(self):
        """Async close (alias for close)"""
        await self.close()
    
    async def ping(self) -> bool:
        """Check Redis connection"""
        try:
            return await self.redis.ping()
        except Exception as e:
            logger.error(f"Redis PING error: {e}")
            return False


# Singleton instance (will be initialized by each service)
redis_client: Optional[RedisClient] = None


def init_redis_client(
    host: str = "localhost",
    port: int = 6379,
    password: Optional[str] = None,
    db: int = 0
) -> RedisClient:
    """Initialize global Redis client"""
    global redis_client
    redis_client = RedisClient(host=host, port=port, password=password, db=db)
    return redis_client

