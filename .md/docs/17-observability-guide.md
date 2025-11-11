# 📊 Hướng Dẫn Sử Dụng Observability Stack

**Mục đích**: Monitor và debug hệ thống microservices

---

## 🎯 TẦM QUAN TRỌNG

**Tại sao cần Observability?**

Khi có 10 microservices chạy độc lập:
- ❓ Service nào đang chạy? Chết chưa?
- ❓ API nào bị chậm? Tốn bao nhiêu memory?
- ❓ Có lỗi gì xảy ra? Ở service nào?
- ❓ User gặp bug → Debug ở đâu?

**Observability giúp trả lời TẤT CẢ!** 🎯

---

## 📊 PHẦN 1: PROMETHEUS - METRICS (SỐ LIỆU)

### Prometheus Là Gì?

**Thu thập số liệu** từ tất cả services:
- CPU, Memory usage
- Request count, response time
- Errors, success rate
- Custom metrics (orders/min, cart size...)

### Cách Sử Dụng Prometheus

#### 1. Mở Prometheus UI

```bash
# Truy cập
http://localhost:9090
```

#### 2. Kiểm Tra Services (Targets)

**Menu**: Status → Targets

**Xem được**:
```
✅ auth-service: UP (last scraped 5s ago)
✅ user-service: UP (last scraped 3s ago)
✅ product-service: UP (last scraped 2s ago)
... (all 10 services)
```

**Nếu thấy DOWN** → Service đó bị chết!

#### 3. Query Metrics (Graph)

**Menu**: Graph tab

**Ví dụ queries hữu ích**:

##### A. Xem Memory Usage (Bộ nhớ)

```promql
# Memory của Auth Service
process_resident_memory_bytes{job="auth-service"}
```

**Kết quả**: Chart hiển thị RAM đang dùng (bytes)

##### B. Xem CPU Usage

```promql
# CPU của tất cả services
rate(process_cpu_seconds_total[5m])
```

**Kết quả**: CPU usage trong 5 phút qua

##### C. Xem HTTP Requests (nếu có custom metrics)

```promql
# Tổng số HTTP requests
http_requests_total
```

##### D. Xem Python Garbage Collection

```promql
# GC stats
python_gc_objects_collected_total{generation="0"}
```

#### 4. Alert Rules (Nâng Cao)

**Cấu hình** trong `observability/prometheus/prometheus.yml`

**Ví dụ**:
```yaml
# Alert khi service DOWN
- alert: ServiceDown
  expr: up == 0
  for: 1m
  annotations:
    summary: "Service {{ $labels.job }} is down!"
```

---

## 📈 PHẦN 2: GRAFANA - VISUALIZATION (BIỂU ĐỒ ĐẸP)

### Grafana Là Gì?

**Tạo dashboards đẹp** từ dữ liệu Prometheus:
- Graphs, gauges, tables
- Real-time updates
- Alerts & notifications
- Chia sẻ dashboards

### Cách Sử Dụng Grafana

#### 1. Mở Grafana UI

```bash
# Truy cập
http://localhost:3001

# Login
Username: admin
Password: admin123
```

#### 2. Kết Nối Prometheus Data Source

**Menu**: Configuration (⚙️) → Data Sources

**Nếu chưa có Prometheus**:
1. Click **"Add data source"**
2. Chọn **"Prometheus"**
3. URL: `http://prometheus:9090`
4. Click **"Save & Test"** → Should see ✅

#### 3. Tạo Dashboard Mới

**Menu**: Create (➕) → Dashboard

##### Example 1: Service Health Dashboard

**Add Panel** → Query:

```promql
# Query
up{job=~".*-service"}

# Visualization: Stat
# Thresholds: 
#   0-0.5 = Red (DOWN)
#   0.5-1 = Green (UP)
```

**Kết quả**: 10 ô vuông, mỗi ô = 1 service (xanh = UP, đỏ = DOWN)

##### Example 2: Memory Usage Chart

**Add Panel** → Query:

```promql
# Query
process_resident_memory_bytes{job=~".*-service"} / 1024 / 1024

# Visualization: Time series
# Unit: MB
# Legend: {{ job }}
```

**Kết quả**: Line chart hiển thị memory của 10 services theo thời gian

##### Example 3: CPU Usage Gauge

**Add Panel** → Query:

```promql
# Query
rate(process_cpu_seconds_total{job="auth-service"}[5m]) * 100

# Visualization: Gauge
# Unit: percent (0-100)
# Thresholds:
#   0-70 = Green
#   70-90 = Yellow
#   90-100 = Red
```

**Kết quả**: Đồng hồ tròn hiển thị % CPU

#### 4. Import Dashboard Có Sẵn

**Menu**: Create (➕) → Import

**Dashboards phổ biến**:
- **Dashboard ID: 1860** - Node Exporter (System metrics)
- **Dashboard ID: 893** - FastAPI metrics
- **Dashboard ID: 12776** - Python application metrics

**Cách import**:
1. Nhập ID (vd: 1860)
2. Click **"Load"**
3. Chọn Prometheus data source
4. Click **"Import"**

#### 5. Save & Share Dashboard

**Click** 💾 (Save) → Đặt tên → Save

**Dashboards được lưu trong**: `observability/grafana/dashboards/`

---

## 📝 PHẦN 3: LOGS - DEBUG VẤN ĐỀ

### Logs Là Gì?

**Ghi lại mọi sự kiện** xảy ra trong services:
- INFO: Normal events (user login, order created...)
- WARNING: Potential issues (slow query, retry...)
- ERROR: Actual problems (API failed, DB error...)

### Cách Xem Logs

#### 1. Xem Logs Realtime

**Terminal commands**:

```bash
# Xem tất cả services
cd /c/Users/Admin/Desktop/micro

# Auth service
tail -f logs/auth.log

# Order service
tail -f logs/order.log

# Inventory service (RabbitMQ consumer)
tail -f logs/inventory.log

# Notification service (RabbitMQ consumer)
tail -f logs/notification.log
```

**Ý nghĩa**:
- `-f` = "follow" (real-time updates)
- `Ctrl+C` để thoát

#### 2. Search Logs

```bash
# Tìm errors trong Auth service
grep "ERROR" logs/auth.log

# Tìm specific order
grep "ORD-1234567890" logs/order.log

# Tìm RabbitMQ events
grep "RabbitMQ" logs/order.log
grep "RabbitMQ" logs/inventory.log
```

#### 3. Xem Logs Của API Calls

**Format**: JSON structured logs

**Example log entry**:
```json
{
  "timestamp": "2025-11-11T03:06:44.812527Z",
  "level": "INFO",
  "logger": "root",
  "message": "Started async RabbitMQ consumer",
  "service_name": "inventory-service",
  "module": "main",
  "function": "lifespan"
}
```

**Readable fields**:
- `timestamp`: Khi nào xảy ra
- `level`: INFO/WARNING/ERROR
- `message`: Nội dung
- `service_name`: Service nào
- `module`, `function`: Code nào

#### 4. Filter Logs By Level

```bash
# Chỉ xem ERRORS
grep '"level": "ERROR"' logs/auth.log

# Chỉ xem WARNINGS
grep '"level": "WARNING"' logs/*.log

# Count errors
grep '"level": "ERROR"' logs/*.log | wc -l
```

---

## 🔍 PHẦN 4: ELK STACK (Nâng Cao)

### ELK Là Gì?

**E**lasticsearch + **L**ogstash + **K**ibana = Centralized logging

**Ưu điểm**:
- Search toàn bộ logs từ 1 chỗ
- Powerful query language
- Beautiful visualizations
- Alerts & notifications

### Cách Sử Dụng Kibana

#### 1. Mở Kibana UI

```bash
# Truy cập
http://localhost:5601
```

#### 2. Setup Index Pattern (First time)

**Menu**: Management → Stack Management → Index Patterns

1. Click **"Create index pattern"**
2. Pattern: `logs-*`
3. Time field: `@timestamp`
4. Click **"Create"**

#### 3. Xem Logs

**Menu**: Analytics → Discover

**Sẽ thấy**:
- Tất cả logs từ 10 services
- Time range selector (last 15 min, 1 hour, today...)
- Search bar (query logs)

#### 4. Search Queries

**Examples**:

```
# Tìm errors
level: "ERROR"

# Tìm trong specific service
service_name: "auth-service"

# Tìm RabbitMQ events
message: "RabbitMQ"

# Combined query
service_name: "order-service" AND level: "ERROR"

# Wildcard search
message: *order*
```

#### 5. Create Visualizations

**Menu**: Analytics → Visualize

**Example**: Error count by service

1. **Type**: Vertical bar chart
2. **Y-axis**: Count
3. **X-axis**: Terms → `service_name.keyword`
4. **Filter**: `level: "ERROR"`
5. Save visualization

---

## 🎯 PHẦN 5: THỰC HÀNH - USE CASES

### Use Case 1: User Báo Lỗi "Không Đặt Được Order"

**Steps to debug**:

1. **Check service health** (Prometheus)
   ```
   http://localhost:9090/targets
   → Kiểm tra Order service UP hay DOWN?
   ```

2. **Check recent logs** (Terminal)
   ```bash
   tail -50 logs/order.log | grep ERROR
   ```

3. **Search specific error** (Kibana)
   ```
   service_name: "order-service" AND level: "ERROR"
   → Xem error message gì?
   ```

4. **Check dependencies**
   - Database connection? → Check logs
   - RabbitMQ connection? → Check logs
   - Inventory service? → Check Prometheus targets

### Use Case 2: Service Chậm, Users Complain

**Steps to investigate**:

1. **Check CPU/Memory** (Grafana)
   - Open Grafana dashboard
   - Look at CPU & memory charts
   - Identify which service is high

2. **Check request rate** (Prometheus)
   ```promql
   rate(http_requests_total[5m])
   ```
   → Service nào có traffic spike?

3. **Check logs for slow queries**
   ```bash
   grep "slow query\|timeout" logs/*.log
   ```

4. **Check database connections**
   ```promql
   # Database pool connections
   db_pool_size{job=~".*-service"}
   ```

### Use Case 3: RabbitMQ Events Không Được Consume

**Steps to debug**:

1. **Check RabbitMQ UI**
   ```
   http://localhost:15672
   → Queues tab
   → Messages > 0 và không giảm? = Problem!
   ```

2. **Check consumer logs**
   ```bash
   # Inventory consumer
   tail -50 logs/inventory.log | grep "RabbitMQ\|consumer"
   
   # Notification consumer
   tail -50 logs/notification.log | grep "RabbitMQ\|consumer"
   ```

3. **Check consumer status** (Logs)
   - Thấy "Connected to RabbitMQ"? ✅
   - Thấy "Listening on queue"? ✅
   - Thấy "Processing message"? ✅

4. **Check publisher** (Order service)
   ```bash
   tail -50 logs/order.log | grep "RabbitMQ\|Published"
   ```

### Use Case 4: Memory Leak Detection

**Steps**:

1. **Grafana dashboard** → Memory chart
   - Xem memory có tăng liên tục không?
   - Nếu tăng mãi không giảm = Memory leak!

2. **Prometheus query**
   ```promql
   # Memory growth rate
   rate(process_resident_memory_bytes[1h])
   ```

3. **Identify service**
   - Service nào có memory cao nhất?

4. **Check logs** → Tìm patterns
   ```bash
   grep "cache\|pool\|connection" logs/problematic-service.log
   ```

---

## 📊 PHẦN 6: CUSTOM METRICS (Nâng Cao)

### Thêm Custom Metrics Vào Service

**Example**: Track orders created per minute

**File**: `services/order/api/routes/orders.py`

```python
from prometheus_client import Counter, Histogram

# Define metrics
orders_created = Counter(
    'orders_created_total', 
    'Total orders created',
    ['status']  # Label
)

order_value = Histogram(
    'order_value_dollars',
    'Order value in USD'
)

@router.post("/", response_model=OrderResponse)
async def create_order(...):
    # ... create order logic ...
    
    # Increment counter
    orders_created.labels(status='success').inc()
    
    # Record value
    order_value.observe(float(order.total))
    
    return order
```

**Sau đó query trong Prometheus**:

```promql
# Orders per minute
rate(orders_created_total[1m])

# Total orders today
increase(orders_created_total[1d])

# Average order value
avg(order_value_dollars)
```

---

## 🎯 BEST PRACTICES

### 1. Log Levels

**Khi nào dùng log level nào?**

```python
# INFO - Normal events (user can see)
logger.info(f"User {user_id} logged in")
logger.info(f"Order {order_number} created")

# WARNING - Potential issues (developer should know)
logger.warning(f"Slow query: {duration}s")
logger.warning(f"Retry attempt {retry_count}/3")

# ERROR - Actual problems (need fixing!)
logger.error(f"Failed to connect to DB: {error}")
logger.error(f"Payment gateway timeout: {error}")
```

### 2. Structured Logging

**GOOD** (JSON):
```python
logger.info(
    "Order created",
    extra={
        "order_id": order.id,
        "user_id": user.id,
        "total": order.total
    }
)
```

**BAD** (String):
```python
logger.info(f"Order {order.id} created by {user.id} for ${order.total}")
```

**Why?** JSON dễ search và filter hơn!

### 3. Metric Naming

**GOOD**:
```
orders_created_total  # Counter
http_request_duration_seconds  # Histogram
active_users_count  # Gauge
```

**BAD**:
```
orders  # Unclear
time  # Too generic
data  # What data?
```

---

## 🔧 TROUBLESHOOTING

### Prometheus Không Scrape Được Service

**Symptoms**: Target shows DOWN

**Solutions**:
1. Check service running: `curl http://localhost:8001/health`
2. Check /metrics endpoint: `curl http://localhost:8001/metrics`
3. Check Prometheus config: `observability/prometheus/prometheus.yml`
4. Restart Prometheus: `docker restart prometheus`

### Grafana Không Hiển thị Data

**Solutions**:
1. Check Prometheus data source connected
2. Check time range (mặc định: last 6 hours)
3. Check query syntax
4. Try "Run queries" button

### Logs Không Có Trong Kibana

**Solutions**:
1. Check ELK stack running: `docker ps | grep elastic`
2. Check Logstash config: `observability/elk/logstash/logstash.conf`
3. Check index exists: Kibana → Management → Index Management
4. Recreate index pattern

### Log Files Quá Lớn

**Solutions**:
```bash
# Xem size
du -h logs/*.log

# Nén logs cũ
gzip logs/auth.log.2024-11-10

# Xóa logs cũ (> 7 days)
find logs/ -name "*.log" -mtime +7 -delete

# Hoặc setup log rotation (production)
```

---

## 📚 TÀI LIỆU THAM KHẢO

### Prometheus
- Docs: https://prometheus.io/docs/
- Query examples: https://prometheus.io/docs/prometheus/latest/querying/examples/
- Best practices: https://prometheus.io/docs/practices/

### Grafana
- Docs: https://grafana.com/docs/
- Dashboard library: https://grafana.com/grafana/dashboards/
- Tutorials: https://grafana.com/tutorials/

### PromQL (Query Language)
- Basics: https://prometheus.io/docs/prometheus/latest/querying/basics/
- Functions: https://prometheus.io/docs/prometheus/latest/querying/functions/

---

## 🎊 TÓM TẮT

**3 Tools chính**:

1. **Prometheus** 📊
   - Thu thập metrics (numbers)
   - Query với PromQL
   - Targets → Kiểm tra services UP/DOWN

2. **Grafana** 📈
   - Tạo dashboards đẹp
   - Real-time charts
   - Alerts

3. **Logs** 📝
   - Debug issues
   - Search events
   - Structured JSON

**Workflow điển hình**:
```
User reports bug
   ↓
1. Check Prometheus → Service UP?
   ↓
2. Check Grafana → CPU/Memory spike?
   ↓
3. Check Logs → ERROR messages?
   ↓
Fix code → Deploy → Verify metrics
```

**🎓 Bây giờ bạn đã biết cách monitor & debug hệ thống!**

