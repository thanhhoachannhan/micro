# Storage & Caching Strategy

## 1. Tổng Quan

Hệ thống sử dụng 3 loại storage:

| Storage Type | Technology | Purpose | Data Type |
|--------------|-----------|---------|-----------|
| **Primary Database** | PostgreSQL | Transactional data | Structured, relational |
| **Cache** | Redis | Hot data, session, rate limiting | Key-value, temporary |
| **Object Storage** | MinIO | Media files, documents | Unstructured, blob |

---

## 2. MinIO Object Storage

### 2.1. Tại Sao MinIO?

**Benefits**:
- ✅ S3-compatible API (easy migration to AWS S3)
- ✅ Self-hosted (no cloud lock-in)
- ✅ High performance
- ✅ Distributed & scalable
- ✅ Built-in encryption
- ✅ Versioning support

**Use Cases trong hệ thống**:
- Product images & thumbnails
- User avatars
- Review photos
- Documents (invoices, receipts)
- Export files (CSV, PDF reports)

### 2.2. MinIO Setup

**Docker Compose**:
```yaml
# docker-compose.yml
services:
  minio:
    image: minio/minio:latest
    container_name: minio
    ports:
      - "9000:9000"      # API
      - "9001:9001"      # Console
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin123
    command: server /data --console-address ":9001"
    volumes:
      - minio_data:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3
    networks:
      - microservices-network

volumes:
  minio_data:
```

### 2.3. MinIO Client Implementation

```python
# common/storage/minio_client.py
from minio import Minio
from minio.error import S3Error
from typing import BinaryIO, Optional
import io
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

class MinIOClient:
    """
    MinIO client wrapper for file operations
    """
    
    def __init__(
        self,
        endpoint: str = "minio:9000",
        access_key: str = "minioadmin",
        secret_key: str = "minioadmin123",
        secure: bool = False
    ):
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        self._ensure_buckets()
    
    def _ensure_buckets(self):
        """
        Create buckets if they don't exist
        """
        buckets = [
            "product-images",
            "user-avatars",
            "review-photos",
            "documents",
            "exports"
        ]
        
        for bucket in buckets:
            try:
                if not self.client.bucket_exists(bucket):
                    self.client.make_bucket(bucket)
                    logger.info(f"Created bucket: {bucket}")
                    
                    # Set public policy for images
                    if "images" in bucket or "avatars" in bucket or "photos" in bucket:
                        self._set_public_policy(bucket)
            except S3Error as e:
                logger.error(f"Error creating bucket {bucket}: {e}")
    
    def _set_public_policy(self, bucket: str):
        """
        Set bucket policy to allow public read
        """
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": "*"},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{bucket}/*"]
                }
            ]
        }
        
        import json
        self.client.set_bucket_policy(bucket, json.dumps(policy))
    
    def upload_file(
        self,
        bucket: str,
        object_name: str,
        file_data: BinaryIO,
        content_type: str = "application/octet-stream",
        metadata: Optional[dict] = None
    ) -> str:
        """
        Upload file to MinIO
        
        Returns: URL to access the file
        """
        try:
            # Get file size
            file_data.seek(0, io.SEEK_END)
            file_size = file_data.tell()
            file_data.seek(0)
            
            # Upload
            self.client.put_object(
                bucket,
                object_name,
                file_data,
                file_size,
                content_type=content_type,
                metadata=metadata
            )
            
            # Generate URL
            url = f"http://minio:9000/{bucket}/{object_name}"
            logger.info(f"Uploaded file: {url}")
            
            return url
        
        except S3Error as e:
            logger.error(f"Error uploading file: {e}")
            raise Exception(f"Failed to upload file: {str(e)}")
    
    def upload_file_bytes(
        self,
        bucket: str,
        object_name: str,
        file_bytes: bytes,
        content_type: str = "application/octet-stream"
    ) -> str:
        """
        Upload bytes to MinIO
        """
        return self.upload_file(
            bucket,
            object_name,
            io.BytesIO(file_bytes),
            content_type
        )
    
    def download_file(self, bucket: str, object_name: str) -> bytes:
        """
        Download file from MinIO
        """
        try:
            response = self.client.get_object(bucket, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error downloading file: {e}")
            raise Exception(f"Failed to download file: {str(e)}")
    
    def delete_file(self, bucket: str, object_name: str):
        """
        Delete file from MinIO
        """
        try:
            self.client.remove_object(bucket, object_name)
            logger.info(f"Deleted file: {bucket}/{object_name}")
        except S3Error as e:
            logger.error(f"Error deleting file: {e}")
            raise Exception(f"Failed to delete file: {str(e)}")
    
    def list_files(self, bucket: str, prefix: str = "") -> list:
        """
        List files in bucket
        """
        try:
            objects = self.client.list_objects(bucket, prefix=prefix, recursive=True)
            return [obj.object_name for obj in objects]
        except S3Error as e:
            logger.error(f"Error listing files: {e}")
            return []
    
    def get_presigned_url(
        self,
        bucket: str,
        object_name: str,
        expires: timedelta = timedelta(hours=1)
    ) -> str:
        """
        Generate presigned URL for temporary access
        """
        try:
            url = self.client.presigned_get_object(bucket, object_name, expires=expires)
            return url
        except S3Error as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise Exception(f"Failed to generate URL: {str(e)}")
    
    def copy_file(
        self,
        src_bucket: str,
        src_object: str,
        dst_bucket: str,
        dst_object: str
    ):
        """
        Copy file between buckets
        """
        try:
            self.client.copy_object(
                dst_bucket,
                dst_object,
                f"/{src_bucket}/{src_object}"
            )
            logger.info(f"Copied {src_bucket}/{src_object} to {dst_bucket}/{dst_object}")
        except S3Error as e:
            logger.error(f"Error copying file: {e}")
            raise Exception(f"Failed to copy file: {str(e)}")

# Singleton instance
minio_client = MinIOClient()
```

### 2.4. Image Upload Endpoint

```python
# services/product/api/routes/products.py
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from PIL import Image
import io
import uuid
from datetime import datetime

router = APIRouter()

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

def validate_image(file: UploadFile) -> bool:
    """
    Validate uploaded image
    """
    # Check extension
    extension = file.filename.split(".")[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {ALLOWED_EXTENSIONS}")
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"File too large. Max: {MAX_FILE_SIZE / 1024 / 1024}MB")
    
    return True

def create_thumbnail(image_bytes: bytes, size: tuple = (300, 300)) -> bytes:
    """
    Create thumbnail from image
    """
    image = Image.open(io.BytesIO(image_bytes))
    image.thumbnail(size, Image.Resampling.LANCZOS)
    
    # Convert to RGB if necessary
    if image.mode in ("RGBA", "P"):
        image = image.convert("RGB")
    
    # Save to bytes
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=85)
    return output.getvalue()

@router.post("/products/{product_id}/images")
async def upload_product_image(
    product_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload product image
    """
    # Validate image
    validate_image(file)
    
    # Check if product exists and user owns it
    product = await db.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if str(product.seller_id) != current_user["user_id"] and "ADMIN" not in current_user["roles"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Read file
    image_bytes = await file.read()
    
    # Generate unique filename
    file_extension = file.filename.split(".")[-1].lower()
    unique_filename = f"{product_id}/{uuid.uuid4()}.{file_extension}"
    thumbnail_filename = f"{product_id}/{uuid.uuid4()}_thumb.jpg"
    
    # Upload original image
    image_url = minio_client.upload_file_bytes(
        bucket="product-images",
        object_name=unique_filename,
        file_bytes=image_bytes,
        content_type=file.content_type
    )
    
    # Create and upload thumbnail
    thumbnail_bytes = create_thumbnail(image_bytes)
    thumbnail_url = minio_client.upload_file_bytes(
        bucket="product-images",
        object_name=thumbnail_filename,
        file_bytes=thumbnail_bytes,
        content_type="image/jpeg"
    )
    
    # Save to database
    image_record = await db.create_product_image(
        product_id=product_id,
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        alt_text=file.filename
    )
    
    return {
        "id": str(image_record.id),
        "image_url": image_url,
        "thumbnail_url": thumbnail_url
    }

@router.delete("/products/{product_id}/images/{image_id}")
async def delete_product_image(
    product_id: str,
    image_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Delete product image
    """
    # Get image record
    image = await db.get_product_image(image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    
    # Check ownership
    product = await db.get_product(product_id)
    if str(product.seller_id) != current_user["user_id"] and "ADMIN" not in current_user["roles"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Delete from MinIO
    # Extract object name from URL
    image_object_name = image.image_url.split("/")[-2] + "/" + image.image_url.split("/")[-1]
    thumbnail_object_name = image.thumbnail_url.split("/")[-2] + "/" + image.thumbnail_url.split("/")[-1]
    
    minio_client.delete_file("product-images", image_object_name)
    minio_client.delete_file("product-images", thumbnail_object_name)
    
    # Delete from database
    await db.delete_product_image(image_id)
    
    return {"message": "Image deleted successfully"}
```

---

## 3. Redis Caching

### 3.1. Redis Setup

**Docker Compose**:
```yaml
services:
  redis:
    image: redis:7-alpine
    container_name: redis
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes --requirepass redispass123
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - microservices-network

volumes:
  redis_data:
```

### 3.2. Redis Client

```python
# common/cache/redis_client.py
import redis.asyncio as redis
import json
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    """
    Redis client wrapper with async support
    """
    
    def __init__(
        self,
        host: str = "redis",
        port: int = 6379,
        password: str = "redispass123",
        db: int = 0
    ):
        self.redis = redis.Redis(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=True
        )
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        """
        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis GET error: {e}")
            return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 3600  # 1 hour default
    ):
        """
        Set value in cache with TTL
        """
        try:
            await self.redis.setex(
                key,
                ttl,
                json.dumps(value, default=str)
            )
        except Exception as e:
            logger.error(f"Redis SET error: {e}")
    
    async def delete(self, key: str):
        """
        Delete key from cache
        """
        try:
            await self.redis.delete(key)
        except Exception as e:
            logger.error(f"Redis DELETE error: {e}")
    
    async def exists(self, key: str) -> bool:
        """
        Check if key exists
        """
        try:
            return await self.redis.exists(key) > 0
        except Exception as e:
            logger.error(f"Redis EXISTS error: {e}")
            return False
    
    async def incr(self, key: str) -> int:
        """
        Increment counter
        """
        try:
            return await self.redis.incr(key)
        except Exception as e:
            logger.error(f"Redis INCR error: {e}")
            return 0
    
    async def expire(self, key: str, seconds: int):
        """
        Set expiration on key
        """
        try:
            await self.redis.expire(key, seconds)
        except Exception as e:
            logger.error(f"Redis EXPIRE error: {e}")
    
    async def hget(self, name: str, key: str) -> Optional[Any]:
        """
        Get hash field
        """
        try:
            value = await self.redis.hget(name, key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis HGET error: {e}")
            return None
    
    async def hset(self, name: str, key: str, value: Any):
        """
        Set hash field
        """
        try:
            await self.redis.hset(name, key, json.dumps(value, default=str))
        except Exception as e:
            logger.error(f"Redis HSET error: {e}")
    
    async def hgetall(self, name: str) -> dict:
        """
        Get all hash fields
        """
        try:
            data = await self.redis.hgetall(name)
            return {k: json.loads(v) for k, v in data.items()}
        except Exception as e:
            logger.error(f"Redis HGETALL error: {e}")
            return {}
    
    async def lpush(self, key: str, *values):
        """
        Push to list (left)
        """
        try:
            await self.redis.lpush(key, *[json.dumps(v, default=str) for v in values])
        except Exception as e:
            logger.error(f"Redis LPUSH error: {e}")
    
    async def lrange(self, key: str, start: int, end: int) -> list:
        """
        Get list range
        """
        try:
            values = await self.redis.lrange(key, start, end)
            return [json.loads(v) for v in values]
        except Exception as e:
            logger.error(f"Redis LRANGE error: {e}")
            return []
    
    async def zadd(self, key: str, mapping: dict):
        """
        Add to sorted set
        """
        try:
            await self.redis.zadd(key, mapping)
        except Exception as e:
            logger.error(f"Redis ZADD error: {e}")
    
    async def zrange(
        self,
        key: str,
        start: int,
        end: int,
        withscores: bool = False
    ) -> list:
        """
        Get sorted set range
        """
        try:
            return await self.redis.zrange(key, start, end, withscores=withscores)
        except Exception as e:
            logger.error(f"Redis ZRANGE error: {e}")
            return []
    
    async def close(self):
        """
        Close connection
        """
        await self.redis.close()

# Singleton instance
redis_client = RedisClient()
```

### 3.3. Cache Strategies

#### 3.3.1. Cache-Aside Pattern

```python
# services/product/cache.py
from common.cache.redis_client import redis_client

async def get_product(product_id: str):
    """
    Get product with cache-aside pattern
    """
    cache_key = f"product:{product_id}"
    
    # Try cache first
    cached_product = await redis_client.get(cache_key)
    if cached_product:
        logger.info(f"Cache HIT: {cache_key}")
        return cached_product
    
    # Cache miss - query database
    logger.info(f"Cache MISS: {cache_key}")
    product = await db.get_product(product_id)
    
    if product:
        # Store in cache
        await redis_client.set(
            cache_key,
            product.dict(),
            ttl=3600  # 1 hour
        )
    
    return product

async def update_product(product_id: str, data: dict):
    """
    Update product and invalidate cache
    """
    # Update database
    product = await db.update_product(product_id, data)
    
    # Invalidate cache
    await redis_client.delete(f"product:{product_id}")
    
    return product
```

#### 3.3.2. Write-Through Pattern

```python
async def update_product_write_through(product_id: str, data: dict):
    """
    Update product with write-through caching
    """
    # Update database
    product = await db.update_product(product_id, data)
    
    # Update cache immediately
    cache_key = f"product:{product_id}"
    await redis_client.set(cache_key, product.dict(), ttl=3600)
    
    return product
```

#### 3.3.3. Cache Warming

```python
async def warm_cache():
    """
    Pre-load hot data into cache
    """
    # Get featured products
    featured_products = await db.get_featured_products(limit=50)
    
    for product in featured_products:
        cache_key = f"product:{product.id}"
        await redis_client.set(cache_key, product.dict(), ttl=3600)
    
    logger.info(f"Warmed cache with {len(featured_products)} products")

# Run on startup
@app.on_event("startup")
async def startup():
    await warm_cache()
```

### 3.4. Cache Use Cases

#### Cart Storage (Primary in Redis)

```python
# services/cart/cache.py

async def get_cart(user_id: str) -> dict:
    """
    Get user's cart from Redis
    """
    cache_key = f"cart:{user_id}"
    cart = await redis_client.hgetall(cache_key)
    return cart if cart else {"items": [], "total": 0}

async def add_to_cart(user_id: str, product_id: str, quantity: int):
    """
    Add item to cart in Redis
    """
    cache_key = f"cart:{user_id}"
    
    # Get current cart
    cart = await get_cart(user_id)
    
    # Get product price
    product = await get_product(product_id)
    
    # Add/update item
    items = cart.get("items", [])
    existing_item = next((item for item in items if item["product_id"] == product_id), None)
    
    if existing_item:
        existing_item["quantity"] += quantity
    else:
        items.append({
            "product_id": product_id,
            "name": product["name"],
            "price": product["price"],
            "quantity": quantity
        })
    
    # Calculate total
    total = sum(item["price"] * item["quantity"] for item in items)
    
    # Save to Redis
    await redis_client.hset(cache_key, "items", items)
    await redis_client.hset(cache_key, "total", total)
    await redis_client.expire(cache_key, 86400 * 7)  # 7 days
    
    return {"items": items, "total": total}
```

#### Session Storage

```python
# Session management
async def create_session(user_id: str, session_data: dict) -> str:
    """
    Create user session
    """
    session_id = str(uuid.uuid4())
    cache_key = f"session:{session_id}"
    
    await redis_client.set(
        cache_key,
        {**session_data, "user_id": user_id},
        ttl=3600  # 1 hour
    )
    
    return session_id

async def get_session(session_id: str) -> Optional[dict]:
    """
    Get session data
    """
    cache_key = f"session:{session_id}"
    return await redis_client.get(cache_key)

async def delete_session(session_id: str):
    """
    Delete session (logout)
    """
    cache_key = f"session:{session_id}"
    await redis_client.delete(cache_key)
```

#### Rate Limiting

```python
# Rate limiting with Redis
async def check_rate_limit(
    user_id: str,
    limit: int = 100,
    window: int = 60
) -> bool:
    """
    Check if user exceeded rate limit
    """
    cache_key = f"rate_limit:{user_id}:{datetime.utcnow().strftime('%Y%m%d%H%M')}"
    
    # Increment counter
    count = await redis_client.incr(cache_key)
    
    # Set expiry on first request
    if count == 1:
        await redis_client.expire(cache_key, window)
    
    # Check limit
    if count > limit:
        return False  # Rate limit exceeded
    
    return True
```

#### Leaderboard (Sorted Set)

```python
# Product views leaderboard
async def increment_product_views(product_id: str):
    """
    Increment product view count
    """
    await redis_client.zadd("product_views", {product_id: 1})

async def get_trending_products(limit: int = 10) -> list:
    """
    Get most viewed products
    """
    product_ids = await redis_client.zrange(
        "product_views",
        0,
        limit - 1,
        withscores=True,
        desc=True
    )
    
    # Fetch product details
    products = []
    for product_id, views in product_ids:
        product = await get_product(product_id)
        if product:
            product["views"] = int(views)
            products.append(product)
    
    return products
```

---

## 4. Caching Best Practices

### 4.1. Cache Key Naming Convention

```python
# Consistent key naming
"resource:identifier:field"

Examples:
- "product:uuid-1234:details"
- "user:uuid-5678:profile"
- "cart:uuid-9012:items"
- "session:session-id-1234"
- "rate_limit:user:uuid:202411101200"
```

### 4.2. TTL Strategy

| Data Type | TTL | Reason |
|-----------|-----|--------|
| **Product details** | 1 hour | Changes infrequently |
| **User profile** | 30 minutes | Can change occasionally |
| **Cart** | 7 days | User session |
| **Session** | 1 hour | Security |
| **Rate limit counters** | 1 minute | Short window |
| **Search results** | 15 minutes | Frequently updated |
| **Trending products** | 5 minutes | Real-time data |

### 4.3. Cache Invalidation

```python
# Event-driven cache invalidation
@event_consumer.register("product.updated")
async def invalidate_product_cache(event: dict):
    """
    Invalidate product cache when updated
    """
    product_id = event["product_id"]
    
    # Delete cache keys
    await redis_client.delete(f"product:{product_id}")
    await redis_client.delete(f"product:{product_id}:details")
    
    # Invalidate related caches
    category_id = event.get("category_id")
    if category_id:
        await redis_client.delete(f"category:{category_id}:products")
```

### 4.4. Cache Stampede Prevention

```python
# Prevent cache stampede with locking
import asyncio

async def get_product_with_lock(product_id: str):
    """
    Get product with cache stampede prevention
    """
    cache_key = f"product:{product_id}"
    lock_key = f"lock:{cache_key}"
    
    # Try cache
    cached = await redis_client.get(cache_key)
    if cached:
        return cached
    
    # Try to acquire lock
    lock_acquired = await redis_client.set(
        lock_key,
        "1",
        nx=True,  # Only set if not exists
        ex=10  # Expire in 10 seconds
    )
    
    if lock_acquired:
        # This instance rebuilds cache
        try:
            product = await db.get_product(product_id)
            await redis_client.set(cache_key, product.dict(), ttl=3600)
            return product
        finally:
            await redis_client.delete(lock_key)
    else:
        # Wait for other instance to rebuild cache
        for _ in range(20):  # Max 2 seconds
            await asyncio.sleep(0.1)
            cached = await redis_client.get(cache_key)
            if cached:
                return cached
        
        # Fallback to database
        return await db.get_product(product_id)
```

### 4.5. Cache Monitoring

```python
# Track cache hit rate
class CacheMetrics:
    def __init__(self):
        self.hits = 0
        self.misses = 0
    
    def record_hit(self):
        self.hits += 1
    
    def record_miss(self):
        self.misses += 1
    
    def get_hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

cache_metrics = CacheMetrics()

# In get function
async def get_with_metrics(key: str):
    value = await redis_client.get(key)
    if value:
        cache_metrics.record_hit()
    else:
        cache_metrics.record_miss()
    return value

# Expose metrics endpoint
@router.get("/metrics/cache")
async def cache_metrics_endpoint():
    return {
        "hit_rate": cache_metrics.get_hit_rate(),
        "hits": cache_metrics.hits,
        "misses": cache_metrics.misses
    }
```

---

## 5. Storage Summary

### 5.1. When to Use What

| Use Case | Storage | Why |
|----------|---------|-----|
| **User data** | PostgreSQL | Relational, ACID |
| **Order data** | PostgreSQL | Transactional |
| **Product images** | MinIO | Large files, S3-compatible |
| **Hot product data** | Redis | Fast reads |
| **Shopping cart** | Redis + PostgreSQL | Fast R/W + persistence |
| **Session data** | Redis | Temporary, fast access |
| **Rate limiting** | Redis | Atomic counters |
| **Search results** | Redis (cache) + Elasticsearch | Fast retrieval |

### 5.2. Performance Tips

1. ✅ **Use Redis for hot data** (>80% of reads)
2. ✅ **Set appropriate TTLs** (don't cache forever)
3. ✅ **Implement cache warming** for critical data
4. ✅ **Use MinIO for large files** (not in database)
5. ✅ **Monitor cache hit rates** (target >80%)
6. ✅ **Implement graceful degradation** (if cache fails, query DB)
7. ✅ **Use connection pooling** for Redis & PostgreSQL
8. ✅ **Compress large values** before caching
9. ✅ **Batch operations** when possible
10. ✅ **Use pipeline** for multiple Redis commands

### 5.3. Data Flow Example

```
User Request: Get Product Details
    ↓
1. Check Redis Cache
    ├─ HIT → Return immediately
    └─ MISS ↓
2. Query PostgreSQL
    ↓
3. Load Images from MinIO URLs
    ↓
4. Store in Redis Cache
    ↓
5. Return to User
```

---

## 6. Backup & Recovery

### 6.1. PostgreSQL Backups

```bash
# Daily automated backups
0 2 * * * docker exec postgres pg_dumpall -U postgres | gzip > /backups/postgres_$(date +\%Y\%m\%d).sql.gz

# Restore
gunzip -c /backups/postgres_20241110.sql.gz | docker exec -i postgres psql -U postgres
```

### 6.2. Redis Persistence

```conf
# redis.conf
appendonly yes
appendfsync everysec
save 900 1
save 300 10
save 60 10000
```

### 6.3. MinIO Backup

```bash
# Sync to S3
mc mirror minio/product-images s3/backup-bucket/product-images
```

