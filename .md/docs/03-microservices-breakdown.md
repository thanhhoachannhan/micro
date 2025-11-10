# Phân Rã Microservices Chi Tiết

## 1. Danh Sách Microservices

### Core Services (6)
1. **Auth Service** - Xác thực & ủy quyền
2. **User Service** - Quản lý người dùng
3. **Product Service** - Quản lý sản phẩm
4. **Order Service** - Quản lý đơn hàng
5. **Cart Service** - Giỏ hàng
6. **Payment Service** - Thanh toán

### Supporting Services (4)
7. **Inventory Service** - Quản lý tồn kho
8. **Notification Service** - Gửi thông báo
9. **Review Service** - Đánh giá sản phẩm
10. **Search Service** - Tìm kiếm & filter

### Optional Services (3)
11. **Shipping Service** - Vận chuyển
12. **Analytics Service** - Phân tích dữ liệu
13. **Recommendation Service** - Gợi ý sản phẩm

---

## 2. Chi Tiết Từng Service

### 2.1. Auth Service

**Mô tả**: Service trung tâm cho authentication & authorization

**Trách nhiệm**:
- User authentication (login/logout)
- JWT token generation & validation
- Refresh token management
- Password hashing & verification
- Role & permission management
- OAuth2 integration (Google, Facebook)
- Two-factor authentication (2FA)

**Database Schema** (`auth_db`):
```sql
-- Users Table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Roles Table
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT
);

-- Permissions Table
CREATE TABLE permissions (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    resource VARCHAR(50) NOT NULL,
    action VARCHAR(50) NOT NULL
);

-- User Roles (Many-to-Many)
CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

-- Role Permissions (Many-to-Many)
CREATE TABLE role_permissions (
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

-- Refresh Tokens Table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Password Reset Tokens
CREATE TABLE password_reset_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**REST Endpoints**:
```
POST   /auth/register          - Đăng ký user mới
POST   /auth/login             - Đăng nhập
POST   /auth/logout            - Đăng xuất
POST   /auth/refresh           - Refresh access token
POST   /auth/verify-email      - Xác thực email
POST   /auth/forgot-password   - Quên mật khẩu
POST   /auth/reset-password    - Reset mật khẩu
GET    /auth/me                - Lấy thông tin user hiện tại
POST   /auth/validate-token    - Validate JWT token
```

**gRPC Methods**:
```protobuf
service AuthService {
  rpc ValidateToken(TokenRequest) returns (TokenResponse);
  rpc GetUserPermissions(UserRequest) returns (PermissionsResponse);
  rpc CheckPermission(PermissionRequest) returns (PermissionResponse);
}
```

**Events Published**:
- `user.registered` - Khi user đăng ký thành công
- `user.logged_in` - Khi user đăng nhập
- `password.reset` - Khi password được reset

**Events Consumed**:
- None (Auth là starting point)

**Redis Cache**:
- JWT blacklist (logout tokens)
- Rate limiting (login attempts)
- Session data

---

### 2.2. User Service

**Mô tả**: Quản lý thông tin profile & preferences của user

**Trách nhiệm**:
- User profile management (CRUD)
- Address management
- Wishlist management
- User preferences & settings
- Profile image upload (MinIO)
- User activity tracking

**Database Schema** (`user_db`):
```sql
-- User Profiles Table
CREATE TABLE user_profiles (
    user_id UUID PRIMARY KEY,  -- Same as Auth Service user_id
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(20),
    date_of_birth DATE,
    gender VARCHAR(10),
    avatar_url VARCHAR(500),
    bio TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Addresses Table
CREATE TABLE addresses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES user_profiles(user_id) ON DELETE CASCADE,
    label VARCHAR(50),  -- 'home', 'work', 'other'
    recipient_name VARCHAR(200) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    address_line1 VARCHAR(255) NOT NULL,
    address_line2 VARCHAR(255),
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100),
    postal_code VARCHAR(20),
    country VARCHAR(100) NOT NULL,
    is_default BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Wishlist Table
CREATE TABLE wishlists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES user_profiles(user_id) ON DELETE CASCADE,
    product_id UUID NOT NULL,  -- Reference to Product Service
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User Preferences Table
CREATE TABLE user_preferences (
    user_id UUID PRIMARY KEY REFERENCES user_profiles(user_id) ON DELETE CASCADE,
    language VARCHAR(10) DEFAULT 'en',
    currency VARCHAR(3) DEFAULT 'USD',
    timezone VARCHAR(50) DEFAULT 'UTC',
    notification_email BOOLEAN DEFAULT true,
    notification_sms BOOLEAN DEFAULT false,
    notification_push BOOLEAN DEFAULT true,
    newsletter_subscribed BOOLEAN DEFAULT false,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User Activity Log
CREATE TABLE user_activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES user_profiles(user_id) ON DELETE CASCADE,
    activity_type VARCHAR(50) NOT NULL,  -- 'profile_updated', 'address_added', etc.
    metadata JSONB,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_activities_user_id ON user_activities(user_id);
CREATE INDEX idx_activities_created_at ON user_activities(created_at);
```

**REST Endpoints**:
```
GET    /users/{user_id}                - Lấy profile
PUT    /users/{user_id}                - Cập nhật profile
DELETE /users/{user_id}                - Xóa user
POST   /users/{user_id}/avatar         - Upload avatar
GET    /users/{user_id}/addresses      - Lấy danh sách địa chỉ
POST   /users/{user_id}/addresses      - Thêm địa chỉ mới
PUT    /users/{user_id}/addresses/{id} - Cập nhật địa chỉ
DELETE /users/{user_id}/addresses/{id} - Xóa địa chỉ
GET    /users/{user_id}/wishlist       - Lấy wishlist
POST   /users/{user_id}/wishlist       - Thêm sản phẩm vào wishlist
DELETE /users/{user_id}/wishlist/{id}  - Xóa khỏi wishlist
GET    /users/{user_id}/preferences    - Lấy preferences
PUT    /users/{user_id}/preferences    - Cập nhật preferences
GET    /users/{user_id}/activities     - Lấy activity log
```

**gRPC Methods**:
```protobuf
service UserService {
  rpc GetUserProfile(UserIdRequest) returns (UserProfileResponse);
  rpc GetDefaultAddress(UserIdRequest) returns (AddressResponse);
  rpc GetUserPreferences(UserIdRequest) returns (PreferencesResponse);
  rpc ValidateUserExists(UserIdRequest) returns (ExistsResponse);
}
```

**Events Published**:
- `user.profile.updated` - Profile được cập nhật
- `user.address.added` - Địa chỉ mới được thêm
- `user.wishlist.updated` - Wishlist thay đổi

**Events Consumed**:
- `user.registered` - Tạo user profile mới khi user đăng ký

**Redis Cache**:
- User profile data (TTL: 1 hour)
- User addresses (TTL: 30 minutes)
- User preferences (TTL: 24 hours)

---

### 2.3. Product Service

**Mô tả**: Quản lý catalog sản phẩm

**Trách nhiệm**:
- Product CRUD operations
- Category & brand management
- Product images (MinIO)
- Product variants (size, color, etc.)
- Product attributes & specifications
- Product search indexing (sync to Search Service)
- Pricing & discounts

**Database Schema** (`product_db`):
```sql
-- Categories Table
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    parent_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    name VARCHAR(200) NOT NULL,
    slug VARCHAR(250) UNIQUE NOT NULL,
    description TEXT,
    image_url VARCHAR(500),
    is_active BOOLEAN DEFAULT true,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Brands Table
CREATE TABLE brands (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) UNIQUE NOT NULL,
    slug VARCHAR(250) UNIQUE NOT NULL,
    description TEXT,
    logo_url VARCHAR(500),
    website VARCHAR(500),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products Table
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seller_id UUID NOT NULL,  -- Reference to User Service
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    brand_id UUID REFERENCES brands(id) ON DELETE SET NULL,
    name VARCHAR(500) NOT NULL,
    slug VARCHAR(550) UNIQUE NOT NULL,
    description TEXT,
    short_description VARCHAR(500),
    sku VARCHAR(100) UNIQUE NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    sale_price DECIMAL(10, 2),
    cost_price DECIMAL(10, 2),
    is_active BOOLEAN DEFAULT true,
    is_featured BOOLEAN DEFAULT false,
    weight DECIMAL(10, 2),  -- in kg
    dimensions JSONB,  -- {length, width, height}
    meta_title VARCHAR(200),
    meta_description VARCHAR(500),
    meta_keywords TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product Images Table
CREATE TABLE product_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    image_url VARCHAR(500) NOT NULL,
    thumbnail_url VARCHAR(500),
    alt_text VARCHAR(255),
    display_order INTEGER DEFAULT 0,
    is_primary BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product Variants Table (e.g., size, color)
CREATE TABLE product_variants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    sku VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,  -- 'Red - Large'
    attributes JSONB NOT NULL,  -- {'color': 'red', 'size': 'L'}
    price_adjustment DECIMAL(10, 2) DEFAULT 0,
    stock_quantity INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product Attributes Table
CREATE TABLE product_attributes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    attribute_name VARCHAR(100) NOT NULL,
    attribute_value TEXT NOT NULL,
    display_order INTEGER DEFAULT 0
);

-- Product Statistics (denormalized for performance)
CREATE TABLE product_stats (
    product_id UUID PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    view_count INTEGER DEFAULT 0,
    order_count INTEGER DEFAULT 0,
    rating_avg DECIMAL(3, 2) DEFAULT 0,
    rating_count INTEGER DEFAULT 0,
    review_count INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_brand ON products(brand_id);
CREATE INDEX idx_products_seller ON products(seller_id);
CREATE INDEX idx_products_slug ON products(slug);
CREATE INDEX idx_products_active ON products(is_active);
```

**REST Endpoints**:
```
GET    /products                    - Lấy danh sách sản phẩm (pagination, filter)
POST   /products                    - Tạo sản phẩm mới (seller/admin)
GET    /products/{id}               - Lấy chi tiết sản phẩm
PUT    /products/{id}               - Cập nhật sản phẩm
DELETE /products/{id}               - Xóa sản phẩm
POST   /products/{id}/images        - Upload ảnh sản phẩm
GET    /products/{id}/variants      - Lấy variants
POST   /products/{id}/variants      - Thêm variant
GET    /categories                  - Lấy danh sách categories
POST   /categories                  - Tạo category (admin)
GET    /categories/{id}/products    - Lấy sản phẩm theo category
GET    /brands                      - Lấy danh sách brands
POST   /brands                      - Tạo brand (admin)
GET    /products/{id}/stats         - Lấy thống kê sản phẩm
```

**gRPC Methods**:
```protobuf
service ProductService {
  rpc GetProduct(ProductIdRequest) returns (ProductResponse);
  rpc GetProducts(ProductIdsRequest) returns (ProductsResponse);
  rpc CheckProductAvailability(ProductIdRequest) returns (AvailabilityResponse);
  rpc UpdateProductStats(StatsRequest) returns (Empty);
  rpc GetProductPrice(ProductIdRequest) returns (PriceResponse);
}
```

**Events Published**:
- `product.created` - Sản phẩm mới được tạo
- `product.updated` - Sản phẩm được cập nhật
- `product.deleted` - Sản phẩm bị xóa
- `product.price.changed` - Giá sản phẩm thay đổi
- `product.stock.updated` - Tồn kho thay đổi (sync từ Inventory)

**Events Consumed**:
- `order.item.sold` - Cập nhật product stats
- `review.created` - Cập nhật rating/review count
- `inventory.stock.updated` - Sync stock info

**Redis Cache**:
- Product details (TTL: 1 hour)
- Product list by category (TTL: 30 minutes)
- Featured products (TTL: 1 hour)
- Product stats (TTL: 15 minutes)

---

### 2.4. Order Service

**Mô tả**: Quản lý đơn hàng & orchestrate order workflow

**Trách nhiệm**:
- Order creation & management
- Order status tracking
- Order history
- Saga orchestration (order → payment → inventory → shipping)
- Invoice generation
- Order cancellation & refund

**Database Schema** (`order_db`):
```sql
-- Orders Table
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_number VARCHAR(50) UNIQUE NOT NULL,
    user_id UUID NOT NULL,
    status VARCHAR(50) NOT NULL,  -- PENDING, CONFIRMED, PROCESSING, SHIPPED, DELIVERED, CANCELLED, REFUNDED
    subtotal DECIMAL(10, 2) NOT NULL,
    tax DECIMAL(10, 2) DEFAULT 0,
    shipping_fee DECIMAL(10, 2) DEFAULT 0,
    discount DECIMAL(10, 2) DEFAULT 0,
    total DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    
    -- Shipping Info (denormalized)
    shipping_address JSONB NOT NULL,
    shipping_method VARCHAR(50),
    
    -- Payment Info
    payment_method VARCHAR(50),
    payment_status VARCHAR(50),  -- PENDING, PAID, FAILED, REFUNDED
    
    -- Metadata
    notes TEXT,
    metadata JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMP,
    shipped_at TIMESTAMP,
    delivered_at TIMESTAMP,
    cancelled_at TIMESTAMP
);

-- Order Items Table
CREATE TABLE order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    product_id UUID NOT NULL,
    product_variant_id UUID,
    product_name VARCHAR(500) NOT NULL,
    product_sku VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10, 2) NOT NULL,
    discount DECIMAL(10, 2) DEFAULT 0,
    total DECIMAL(10, 2) NOT NULL,
    
    -- Snapshot of product data at order time
    product_snapshot JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Order Status History Table
CREATE TABLE order_status_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    from_status VARCHAR(50),
    to_status VARCHAR(50) NOT NULL,
    notes TEXT,
    changed_by UUID,  -- User who made the change
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Order Saga State (for distributed transaction)
CREATE TABLE order_saga_state (
    order_id UUID PRIMARY KEY REFERENCES orders(id) ON DELETE CASCADE,
    saga_status VARCHAR(50) NOT NULL,  -- STARTED, PAYMENT_PENDING, INVENTORY_RESERVED, COMPLETED, COMPENSATING, FAILED
    current_step VARCHAR(50),
    steps_completed JSONB,  -- Array of completed steps
    compensation_needed BOOLEAN DEFAULT false,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Refunds Table
CREATE TABLE refunds (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    amount DECIMAL(10, 2) NOT NULL,
    reason TEXT,
    status VARCHAR(50) NOT NULL,  -- PENDING, PROCESSING, COMPLETED, FAILED
    refund_method VARCHAR(50),
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created ON orders(created_at DESC);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
```

**REST Endpoints**:
```
POST   /orders                     - Tạo order mới (checkout)
GET    /orders                     - Lấy danh sách orders (user's own)
GET    /orders/{id}                - Lấy chi tiết order
PUT    /orders/{id}                - Cập nhật order (admin)
POST   /orders/{id}/cancel         - Hủy order
GET    /orders/{id}/status-history - Lấy lịch sử status
POST   /orders/{id}/refund         - Yêu cầu hoàn tiền
GET    /orders/{id}/invoice        - Download invoice (PDF)
GET    /admin/orders               - Lấy tất cả orders (admin)
PUT    /admin/orders/{id}/status   - Cập nhật status (admin)
```

**gRPC Methods**:
```protobuf
service OrderService {
  rpc GetOrder(OrderIdRequest) returns (OrderResponse);
  rpc GetOrdersByUser(UserIdRequest) returns (OrdersResponse);
  rpc ValidateOrder(OrderIdRequest) returns (ValidationResponse);
  rpc UpdateOrderStatus(StatusUpdateRequest) returns (Empty);
}
```

**Events Published**:
- `order.created` - Order mới được tạo (trigger saga)
- `order.confirmed` - Order confirmed (payment success)
- `order.cancelled` - Order bị hủy
- `order.shipped` - Order được giao cho shipper
- `order.delivered` - Order đã giao thành công
- `order.refunded` - Order được hoàn tiền

**Events Consumed**:
- `payment.completed` - Xác nhận payment thành công
- `payment.failed` - Payment thất bại → cancel order
- `inventory.reserved` - Inventory đã reserve
- `inventory.reservation.failed` - Không đủ hàng → cancel
- `shipping.label.created` - Shipping label sẵn sàng

**Redis Cache**:
- Recent orders by user (TTL: 5 minutes)
- Order counts by status (TTL: 1 minute)

---

### 2.5. Cart Service

**Mô tả**: Quản lý giỏ hàng của user

**Trách nhiệm**:
- Add/remove items from cart
- Update item quantities
- Calculate cart totals
- Apply discount codes
- Cart persistence (guest & logged-in users)
- Cart expiration
- Cart migration (guest → logged-in user)

**Database Schema** (`cart_db`):
```sql
-- Carts Table
CREATE TABLE carts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE,  -- NULL for guest carts
    session_id VARCHAR(255) UNIQUE,  -- For guest carts
    status VARCHAR(20) DEFAULT 'ACTIVE',  -- ACTIVE, ABANDONED, CONVERTED
    subtotal DECIMAL(10, 2) DEFAULT 0,
    discount DECIMAL(10, 2) DEFAULT 0,
    total DECIMAL(10, 2) DEFAULT 0,
    applied_coupon_code VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP
);

-- Cart Items Table
CREATE TABLE cart_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cart_id UUID REFERENCES carts(id) ON DELETE CASCADE,
    product_id UUID NOT NULL,
    product_variant_id UUID,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10, 2) NOT NULL,
    total DECIMAL(10, 2) NOT NULL,
    
    -- Snapshot of product info
    product_name VARCHAR(500),
    product_image VARCHAR(500),
    product_attributes JSONB,
    
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Abandoned Carts (for recovery campaigns)
CREATE TABLE abandoned_carts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cart_id UUID REFERENCES carts(id) ON DELETE CASCADE,
    user_id UUID,
    email VARCHAR(255),
    total_value DECIMAL(10, 2),
    items_count INTEGER,
    abandoned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    recovery_email_sent BOOLEAN DEFAULT false,
    recovered BOOLEAN DEFAULT false
);

-- Discount Coupons (could be separate Promotion Service)
CREATE TABLE coupons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) UNIQUE NOT NULL,
    discount_type VARCHAR(20) NOT NULL,  -- PERCENTAGE, FIXED_AMOUNT, FREE_SHIPPING
    discount_value DECIMAL(10, 2) NOT NULL,
    min_order_value DECIMAL(10, 2),
    max_discount DECIMAL(10, 2),
    usage_limit INTEGER,
    used_count INTEGER DEFAULT 0,
    valid_from TIMESTAMP,
    valid_until TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_carts_user ON carts(user_id);
CREATE INDEX idx_carts_session ON carts(session_id);
CREATE INDEX idx_cart_items_cart ON cart_items(cart_id);
CREATE INDEX idx_cart_items_product ON cart_items(product_id);
```

**REST Endpoints**:
```
GET    /cart                    - Lấy cart hiện tại
POST   /cart/items              - Thêm item vào cart
PUT    /cart/items/{id}         - Cập nhật quantity
DELETE /cart/items/{id}         - Xóa item khỏi cart
DELETE /cart                    - Clear cart
POST   /cart/apply-coupon       - Apply discount code
DELETE /cart/coupon             - Remove coupon
POST   /cart/merge              - Merge guest cart → user cart (after login)
GET    /cart/calculate          - Calculate totals với shipping, tax
POST   /cart/validate           - Validate cart items (stock, price changes)
```

**gRPC Methods**:
```protobuf
service CartService {
  rpc GetCart(CartRequest) returns (CartResponse);
  rpc ValidateCart(CartRequest) returns (ValidationResponse);
  rpc ClearCart(CartRequest) returns (Empty);
  rpc GetCartItemCount(CartRequest) returns (CountResponse);
}
```

**Events Published**:
- `cart.item.added` - Item được thêm vào cart
- `cart.item.removed` - Item bị xóa khỏi cart
- `cart.abandoned` - Cart bị bỏ quên (trigger recovery email)
- `cart.converted` - Cart → Order (checkout success)

**Events Consumed**:
- `product.price.changed` - Cập nhật giá trong cart
- `product.deleted` - Xóa product khỏi cart
- `order.created` - Clear cart sau khi order success

**Redis Cache**:
- Cart data (primary storage cho performance)
  - Key: `cart:{user_id}` hoặc `cart:session:{session_id}`
  - TTL: 7 days
  - Sync to PostgreSQL periodically hoặc on update
- Cart item count (TTL: 5 minutes)

---

### 2.6. Payment Service

**Mô tả**: Xử lý thanh toán & tích hợp payment gateways

**Trách nhiệm**:
- Payment processing (Stripe, PayPal, etc.)
- Payment intent creation
- Payment confirmation
- Refund processing
- Payment method management
- Transaction history
- PCI compliance (không lưu card info)
- Webhook handling từ payment gateways

**Database Schema** (`payment_db`):
```sql
-- Payment Transactions Table
CREATE TABLE payment_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id VARCHAR(255) UNIQUE NOT NULL,
    order_id UUID NOT NULL,
    user_id UUID NOT NULL,
    
    payment_method VARCHAR(50) NOT NULL,  -- CREDIT_CARD, DEBIT_CARD, PAYPAL, BANK_TRANSFER, COD
    payment_gateway VARCHAR(50),  -- STRIPE, PAYPAL, etc.
    
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    
    status VARCHAR(50) NOT NULL,  -- PENDING, PROCESSING, COMPLETED, FAILED, CANCELLED, REFUNDED
    
    -- Gateway specific data
    gateway_transaction_id VARCHAR(255),
    gateway_response JSONB,
    
    -- Failure info
    failure_reason TEXT,
    failure_code VARCHAR(50),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    failed_at TIMESTAMP
);

-- Refund Transactions Table
CREATE TABLE refund_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    refund_id VARCHAR(255) UNIQUE NOT NULL,
    payment_transaction_id UUID REFERENCES payment_transactions(id) ON DELETE CASCADE,
    order_id UUID NOT NULL,
    
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    reason TEXT,
    
    status VARCHAR(50) NOT NULL,  -- PENDING, PROCESSING, COMPLETED, FAILED
    
    gateway_refund_id VARCHAR(255),
    gateway_response JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

-- Payment Methods (Saved cards, PayPal accounts)
CREATE TABLE saved_payment_methods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    payment_type VARCHAR(50) NOT NULL,
    
    -- Tokenized data (not actual card numbers)
    gateway VARCHAR(50) NOT NULL,
    gateway_payment_method_id VARCHAR(255) NOT NULL,
    
    -- Display info only (last 4 digits, brand)
    display_info JSONB,  -- {'brand': 'visa', 'last4': '4242', 'exp_month': 12, 'exp_year': 2025}
    
    is_default BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Payment Webhooks Log
CREATE TABLE payment_webhooks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gateway VARCHAR(50) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_id VARCHAR(255) UNIQUE NOT NULL,
    payload JSONB NOT NULL,
    processed BOOLEAN DEFAULT false,
    processing_error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP
);

CREATE INDEX idx_transactions_order ON payment_transactions(order_id);
CREATE INDEX idx_transactions_user ON payment_transactions(user_id);
CREATE INDEX idx_transactions_status ON payment_transactions(status);
CREATE INDEX idx_transactions_created ON payment_transactions(created_at DESC);
CREATE INDEX idx_refunds_payment ON refund_transactions(payment_transaction_id);
CREATE INDEX idx_saved_methods_user ON saved_payment_methods(user_id);
```

**REST Endpoints**:
```
POST   /payments/intent                 - Tạo payment intent
POST   /payments/confirm                - Confirm payment
GET    /payments/{id}                   - Lấy payment details
GET    /payments/order/{order_id}       - Lấy payments by order
POST   /payments/{id}/refund            - Tạo refund
GET    /payments/{id}/refund-status     - Check refund status
POST   /webhooks/stripe                 - Stripe webhook endpoint
POST   /webhooks/paypal                 - PayPal webhook endpoint
GET    /payment-methods                 - Lấy saved payment methods
POST   /payment-methods                 - Lưu payment method mới
DELETE /payment-methods/{id}            - Xóa payment method
PUT    /payment-methods/{id}/default    - Set default payment
```

**gRPC Methods**:
```protobuf
service PaymentService {
  rpc CreatePaymentIntent(PaymentIntentRequest) returns (PaymentIntentResponse);
  rpc GetPaymentStatus(PaymentIdRequest) returns (PaymentStatusResponse);
  rpc ProcessRefund(RefundRequest) returns (RefundResponse);
}
```

**Events Published**:
- `payment.pending` - Payment intent được tạo
- `payment.processing` - Payment đang xử lý
- `payment.completed` - Payment thành công
- `payment.failed` - Payment thất bại
- `payment.refunded` - Payment được refund

**Events Consumed**:
- `order.created` - Tạo payment intent
- `order.cancelled` - Cancel/refund payment

**Redis Cache**:
- Payment session data (TTL: 30 minutes)
- Payment status (TTL: 5 minutes)

---

### 2.7. Inventory Service

**Mô tả**: Quản lý tồn kho & stock operations

**Trách nhiệm**:
- Stock management (add, remove, adjust)
- Stock reservation (for pending orders)
- Stock release (on order cancel)
- Low stock alerts
- Stock history & audit
- Multi-warehouse support
- Stock synchronization

**Database Schema** (`inventory_db`):
```sql
-- Warehouses Table
CREATE TABLE warehouses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL,
    address JSONB NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Inventory Stock Table
CREATE TABLE inventory_stock (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    warehouse_id UUID REFERENCES warehouses(id) ON DELETE CASCADE,
    product_id UUID NOT NULL,
    product_variant_id UUID,
    sku VARCHAR(100) NOT NULL,
    
    quantity_available INTEGER NOT NULL DEFAULT 0 CHECK (quantity_available >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    quantity_total INTEGER GENERATED ALWAYS AS (quantity_available + quantity_reserved) STORED,
    
    reorder_point INTEGER DEFAULT 10,  -- Trigger restock alert
    reorder_quantity INTEGER DEFAULT 50,
    
    last_restocked_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(warehouse_id, product_id, product_variant_id)
);

-- Stock Reservations Table
CREATE TABLE stock_reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID UNIQUE NOT NULL,
    inventory_stock_id UUID REFERENCES inventory_stock(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status VARCHAR(50) NOT NULL,  -- RESERVED, RELEASED, FULFILLED
    expires_at TIMESTAMP,  -- Auto-release if not confirmed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    released_at TIMESTAMP
);

-- Stock Movements Table (Audit log)
CREATE TABLE stock_movements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inventory_stock_id UUID REFERENCES inventory_stock(id) ON DELETE CASCADE,
    movement_type VARCHAR(50) NOT NULL,  -- RESTOCK, SALE, RETURN, ADJUSTMENT, RESERVATION, RELEASE
    quantity INTEGER NOT NULL,  -- Positive for add, negative for subtract
    reference_id UUID,  -- Order ID, Purchase Order ID, etc.
    reference_type VARCHAR(50),  -- ORDER, RETURN, ADJUSTMENT
    notes TEXT,
    performed_by UUID,  -- User ID
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Low Stock Alerts
CREATE TABLE stock_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inventory_stock_id UUID REFERENCES inventory_stock(id) ON DELETE CASCADE,
    alert_type VARCHAR(50) NOT NULL,  -- LOW_STOCK, OUT_OF_STOCK
    threshold INTEGER,
    current_quantity INTEGER,
    is_acknowledged BOOLEAN DEFAULT false,
    acknowledged_by UUID,
    acknowledged_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_stock_warehouse_product ON inventory_stock(warehouse_id, product_id);
CREATE INDEX idx_stock_sku ON inventory_stock(sku);
CREATE INDEX idx_reservations_order ON stock_reservations(order_id);
CREATE INDEX idx_reservations_expires ON stock_reservations(expires_at) WHERE status = 'RESERVED';
CREATE INDEX idx_movements_stock ON stock_movements(inventory_stock_id);
CREATE INDEX idx_movements_created ON stock_movements(created_at DESC);
```

**REST Endpoints**:
```
GET    /inventory/stock                      - Lấy danh sách stock
GET    /inventory/stock/{product_id}         - Lấy stock by product
POST   /inventory/stock                      - Thêm stock (restock)
PUT    /inventory/stock/{id}                 - Adjust stock
POST   /inventory/reserve                    - Reserve stock (cho order)
POST   /inventory/release                    - Release reservation
GET    /inventory/reservations/{order_id}    - Lấy reservations by order
GET    /inventory/movements                  - Lấy stock movements (audit)
GET    /inventory/alerts                     - Lấy low stock alerts
GET    /warehouses                           - Lấy danh sách warehouses
POST   /warehouses                           - Tạo warehouse (admin)
```

**gRPC Methods**:
```protobuf
service InventoryService {
  rpc CheckAvailability(AvailabilityRequest) returns (AvailabilityResponse);
  rpc ReserveStock(ReservationRequest) returns (ReservationResponse);
  rpc ReleaseStock(ReservationRequest) returns (Empty);
  rpc GetStockLevel(ProductIdRequest) returns (StockLevelResponse);
  rpc UpdateStock(StockUpdateRequest) returns (Empty);
}
```

**Events Published**:
- `inventory.reserved` - Stock được reserve
- `inventory.released` - Reservation được release
- `inventory.low_stock` - Stock dưới reorder point
- `inventory.out_of_stock` - Stock = 0
- `inventory.restocked` - Stock được nhập thêm
- `inventory.stock.updated` - Stock level thay đổi

**Events Consumed**:
- `order.created` - Reserve stock
- `order.cancelled` - Release stock
- `order.delivered` - Confirm stock deduction
- `order.refunded` - Return stock

**Redis Cache**:
- Stock levels by product (TTL: 1 minute)
- Reservation locks (để prevent overselling)

---

### 2.8. Notification Service

**Mô tả**: Gửi notifications qua nhiều channels

**Trách nhiệm**:
- Email notifications (SMTP, SendGrid, AWS SES)
- SMS notifications (Twilio)
- Push notifications (Firebase Cloud Messaging)
- In-app notifications
- Notification templates
- Notification preferences
- Delivery tracking
- Retry failed notifications

**Database Schema** (`notification_db`):
```sql
-- Notification Templates Table
CREATE TABLE notification_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    type VARCHAR(50) NOT NULL,  -- EMAIL, SMS, PUSH, IN_APP
    subject VARCHAR(500),  -- For email
    body_template TEXT NOT NULL,  -- Jinja2 template
    variables JSONB,  -- Available template variables
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Notifications Table
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    type VARCHAR(50) NOT NULL,  -- EMAIL, SMS, PUSH, IN_APP
    channel VARCHAR(50),  -- SENDGRID, TWILIO, FCM
    template_name VARCHAR(100),
    
    subject VARCHAR(500),
    content TEXT NOT NULL,
    
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',  -- PENDING, SENT, FAILED, READ
    
    -- Delivery info
    sent_at TIMESTAMP,
    delivered_at TIMESTAMP,
    read_at TIMESTAMP,
    failed_at TIMESTAMP,
    failure_reason TEXT,
    
    -- Retry logic
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    next_retry_at TIMESTAMP,
    
    -- Metadata
    reference_id UUID,  -- Order ID, etc.
    reference_type VARCHAR(50),  -- ORDER, USER, PRODUCT
    metadata JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- In-App Notifications (separate for UI display)
CREATE TABLE in_app_notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    action_url VARCHAR(500),
    icon VARCHAR(100),
    is_read BOOLEAN DEFAULT false,
    read_at TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Notification Preferences (per user)
CREATE TABLE notification_preferences (
    user_id UUID PRIMARY KEY,
    email_order_confirmation BOOLEAN DEFAULT true,
    email_order_shipped BOOLEAN DEFAULT true,
    email_order_delivered BOOLEAN DEFAULT true,
    email_promotions BOOLEAN DEFAULT false,
    email_newsletters BOOLEAN DEFAULT false,
    sms_order_updates BOOLEAN DEFAULT false,
    push_order_updates BOOLEAN DEFAULT true,
    push_promotions BOOLEAN DEFAULT false,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Notification Queue (for batching)
CREATE TABLE notification_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID,
    user_id UUID NOT NULL,
    type VARCHAR(50) NOT NULL,
    priority INTEGER DEFAULT 5,  -- 1=highest, 10=lowest
    scheduled_for TIMESTAMP,
    payload JSONB NOT NULL,
    status VARCHAR(50) DEFAULT 'QUEUED',  -- QUEUED, PROCESSING, SENT, FAILED
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notifications_user ON notifications(user_id);
CREATE INDEX idx_notifications_status ON notifications(status);
CREATE INDEX idx_notifications_created ON notifications(created_at DESC);
CREATE INDEX idx_in_app_user_unread ON in_app_notifications(user_id, is_read);
CREATE INDEX idx_queue_status_priority ON notification_queue(status, priority, scheduled_for);
```

**REST Endpoints**:
```
GET    /notifications                    - Lấy in-app notifications
PUT    /notifications/{id}/read          - Mark as read
DELETE /notifications/{id}               - Delete notification
GET    /notifications/preferences        - Lấy preferences
PUT    /notifications/preferences        - Update preferences
POST   /notifications/test               - Test send notification (admin)
GET    /admin/notifications              - Lấy all notifications (admin)
GET    /admin/notification-stats         - Statistics (admin)
```

**gRPC Methods**:
```protobuf
service NotificationService {
  rpc SendNotification(NotificationRequest) returns (NotificationResponse);
  rpc SendBulkNotification(BulkNotificationRequest) returns (Empty);
  rpc GetNotificationStatus(NotificationIdRequest) returns (StatusResponse);
}
```

**Events Published**:
- `notification.sent` - Notification đã gửi
- `notification.failed` - Gửi notification thất bại
- `notification.read` - User đã đọc notification

**Events Consumed**:
- `user.registered` - Send welcome email
- `order.created` - Send order confirmation
- `order.shipped` - Send shipping notification
- `order.delivered` - Send delivery confirmation
- `payment.completed` - Send payment receipt
- `payment.failed` - Send payment failure notice
- `inventory.low_stock` - Alert admin

**Redis Cache**:
- Unread notification count (TTL: 1 minute)
- Notification preferences (TTL: 1 hour)

---

### 2.9. Review Service

**Mô tả**: Quản lý reviews & ratings

**Trách nhiệm**:
- Product reviews & ratings
- Review moderation
- Verified purchase badge
- Helpful votes
- Review images
- Seller responses
- Review statistics

**Database Schema** (`review_db`):
```sql
-- Reviews Table
CREATE TABLE reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL,
    user_id UUID NOT NULL,
    order_id UUID,  -- For verified purchase
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    title VARCHAR(255),
    content TEXT NOT NULL,
    is_verified_purchase BOOLEAN DEFAULT false,
    is_approved BOOLEAN DEFAULT true,
    is_featured BOOLEAN DEFAULT false,
    
    -- Moderation
    moderation_status VARCHAR(50) DEFAULT 'APPROVED',  -- PENDING, APPROVED, REJECTED
    moderation_notes TEXT,
    moderated_by UUID,
    moderated_at TIMESTAMP,
    
    helpful_count INTEGER DEFAULT 0,
    not_helpful_count INTEGER DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(product_id, user_id)  -- One review per user per product
);

-- Review Images Table
CREATE TABLE review_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id UUID REFERENCES reviews(id) ON DELETE CASCADE,
    image_url VARCHAR(500) NOT NULL,
    thumbnail_url VARCHAR(500),
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Review Helpful Votes
CREATE TABLE review_votes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id UUID REFERENCES reviews(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    vote_type VARCHAR(20) NOT NULL,  -- HELPFUL, NOT_HELPFUL
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(review_id, user_id)
);

-- Seller Responses
CREATE TABLE review_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id UUID UNIQUE REFERENCES reviews(id) ON DELETE CASCADE,
    seller_id UUID NOT NULL,
    response TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Review Statistics (denormalized)
CREATE TABLE product_review_stats (
    product_id UUID PRIMARY KEY,
    total_reviews INTEGER DEFAULT 0,
    average_rating DECIMAL(3, 2) DEFAULT 0,
    rating_1_count INTEGER DEFAULT 0,
    rating_2_count INTEGER DEFAULT 0,
    rating_3_count INTEGER DEFAULT 0,
    rating_4_count INTEGER DEFAULT 0,
    rating_5_count INTEGER DEFAULT 0,
    verified_purchases_count INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reviews_product ON reviews(product_id);
CREATE INDEX idx_reviews_user ON reviews(user_id);
CREATE INDEX idx_reviews_rating ON reviews(rating);
CREATE INDEX idx_reviews_created ON reviews(created_at DESC);
CREATE INDEX idx_votes_review ON review_votes(review_id);
```

**REST Endpoints**:
```
GET    /reviews/product/{product_id}    - Lấy reviews by product
POST   /reviews                         - Tạo review mới
PUT    /reviews/{id}                    - Cập nhật review
DELETE /reviews/{id}                    - Xóa review
POST   /reviews/{id}/images             - Upload review images
POST   /reviews/{id}/vote               - Vote helpful/not helpful
GET    /reviews/{id}/response           - Lấy seller response
POST   /reviews/{id}/response           - Seller reply to review
GET    /reviews/user/{user_id}          - Lấy reviews by user
GET    /reviews/stats/{product_id}      - Lấy review statistics
GET    /admin/reviews/pending           - Lấy pending reviews (moderation)
PUT    /admin/reviews/{id}/moderate     - Moderate review
```

**gRPC Methods**:
```protobuf
service ReviewService {
  rpc GetReviewStats(ProductIdRequest) returns (ReviewStatsResponse);
  rpc GetReviews(ProductIdRequest) returns (ReviewsResponse);
  rpc CanUserReview(ReviewEligibilityRequest) returns (EligibilityResponse);
}
```

**Events Published**:
- `review.created` - Review mới được tạo
- `review.updated` - Review được cập nhật
- `review.deleted` - Review bị xóa
- `review.moderated` - Review được moderate

**Events Consumed**:
- `order.delivered` - Send review request email

**Redis Cache**:
- Product review stats (TTL: 30 minutes)
- Featured reviews (TTL: 1 hour)

---

### 2.10. Search Service

**Mô tả**: Full-text search & filtering

**Trách nhiệm**:
- Product search (full-text)
- Faceted search (filters)
- Autocomplete suggestions
- Search indexing
- Search analytics
- Synonym handling
- Typo tolerance

**Technology**:
- **Elasticsearch** cho search engine
- Sync data từ Product Service

**REST Endpoints**:
```
GET    /search                - Search products
GET    /search/suggest        - Autocomplete suggestions
GET    /search/filters        - Available filters for search
POST   /search/index          - Re-index products (admin)
GET    /search/popular        - Popular search terms
GET    /search/analytics      - Search analytics (admin)
```

**Events Consumed**:
- `product.created` - Index new product
- `product.updated` - Re-index product
- `product.deleted` - Remove from index

---

## 3. Summary Table

| Service | Primary Tech | Database | Message Queue | Cache | Storage |
|---------|-------------|----------|---------------|-------|---------|
| Auth | FastAPI + PyJWT | PostgreSQL | ✓ | Redis | - |
| User | FastAPI | PostgreSQL | ✓ | Redis | MinIO (avatars) |
| Product | FastAPI | PostgreSQL | ✓ | Redis | MinIO (images) |
| Order | FastAPI | PostgreSQL | ✓ (Saga) | Redis | - |
| Cart | FastAPI | PostgreSQL | ✓ | Redis (primary) | - |
| Payment | FastAPI | PostgreSQL | ✓ | Redis | - |
| Inventory | FastAPI | PostgreSQL | ✓ | Redis | - |
| Notification | FastAPI | PostgreSQL | ✓ (Consumer) | Redis | - |
| Review | FastAPI | PostgreSQL | ✓ | Redis | MinIO (images) |
| Search | FastAPI | Elasticsearch | ✓ | Redis | - |

---

## 4. Deployment Strategy

Mỗi service sẽ có:
- **Dockerfile** riêng
- **docker-compose.yml** section riêng
- **Kubernetes manifest** riêng (deployment, service, hpa)
- **Database migration** (Alembic)
- **Health check endpoints**: `/health`, `/ready`
- **Metrics endpoint**: `/metrics` (Prometheus)

---

Tiếp theo tôi sẽ tạo các file chi tiết về giao tiếp giữa services, authentication, data consistency, và deployment.

