# Authentication & Authorization Design

## 1. Tổng Quan

Hệ thống sử dụng **JWT (JSON Web Tokens)** cho authentication và **RBAC (Role-Based Access Control)** cho authorization.

```
┌──────────────────────────────────────────────────────────┐
│                   Auth Architecture                       │
└──────────────────────────────────────────────────────────┘

Client → Login Request → Auth Service
                            ↓
                    Validate Credentials
                            ↓
                    Generate JWT Tokens
                    (Access + Refresh)
                            ↓
                    Return Tokens ← Client
                            
Client → API Request (with JWT) → API Gateway
                                      ↓
                              Validate JWT
                                      ↓
                              Extract Claims
                                      ↓
                              Check Permissions
                                      ↓
                              Forward to Service
```

---

## 2. JWT Token Design

### 2.1. Token Types

**Access Token**:
- Short-lived (15-30 minutes)
- Contains user info & permissions
- Used for API authentication

**Refresh Token**:
- Long-lived (7-30 days)
- Used to get new access tokens
- Stored in database for revocation

### 2.2. Token Structure

**Access Token Payload**:
```json
{
  "user_id": "uuid-1234",
  "email": "user@example.com",
  "username": "johndoe",
  "roles": ["CUSTOMER"],
  "permissions": [
    "order:create",
    "order:read",
    "cart:manage",
    "review:create"
  ],
  "iat": 1234567890,
  "exp": 1234569690,
  "type": "access"
}
```

**Refresh Token Payload**:
```json
{
  "user_id": "uuid-1234",
  "token_id": "refresh-uuid",
  "iat": 1234567890,
  "exp": 1237159890,
  "type": "refresh"
}
```

### 2.3. Implementation

```python
# services/auth/jwt_manager.py
from datetime import datetime, timedelta
import jwt
from typing import Dict, List, Optional
from uuid import uuid4

class JWTManager:
    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 30,
        refresh_token_expire_days: int = 7
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire = timedelta(minutes=access_token_expire_minutes)
        self.refresh_token_expire = timedelta(days=refresh_token_expire_days)
    
    def create_access_token(
        self,
        user_id: str,
        email: str,
        username: str,
        roles: List[str],
        permissions: List[str]
    ) -> str:
        """Generate access token"""
        now = datetime.utcnow()
        payload = {
            "user_id": user_id,
            "email": email,
            "username": username,
            "roles": roles,
            "permissions": permissions,
            "iat": now,
            "exp": now + self.access_token_expire,
            "type": "access"
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token
    
    def create_refresh_token(self, user_id: str) -> tuple[str, str]:
        """Generate refresh token"""
        token_id = str(uuid4())
        now = datetime.utcnow()
        
        payload = {
            "user_id": user_id,
            "token_id": token_id,
            "iat": now,
            "exp": now + self.refresh_token_expire,
            "type": "refresh"
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token, token_id
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verify and decode token"""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise Exception("Token expired")
        except jwt.InvalidTokenError:
            raise Exception("Invalid token")
    
    def decode_token_without_verification(self, token: str) -> Optional[Dict]:
        """Decode token without verification (for debugging)"""
        try:
            payload = jwt.decode(
                token,
                options={"verify_signature": False}
            )
            return payload
        except Exception:
            return None

# Initialize
jwt_manager = JWTManager(
    secret_key=settings.JWT_SECRET_KEY,
    access_token_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    refresh_token_expire_days=settings.REFRESH_TOKEN_EXPIRE_DAYS
)
```

---

## 3. Authentication Flow

### 3.1. User Registration

```python
# services/auth/api/routes/auth.py
from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import re

router = APIRouter(prefix="/auth", tags=["Authentication"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class RegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str
    first_name: str
    last_name: str

class RegisterResponse(BaseModel):
    user_id: str
    email: str
    message: str

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest):
    """
    Register new user
    
    1. Validate input
    2. Check if user exists
    3. Hash password
    4. Create user in database
    5. Publish user.registered event
    6. Send verification email
    """
    
    # Validate password strength
    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    if not re.search(r"[A-Z]", data.password):
        raise HTTPException(status_code=400, detail="Password must contain uppercase letter")
    
    if not re.search(r"[a-z]", data.password):
        raise HTTPException(status_code=400, detail="Password must contain lowercase letter")
    
    if not re.search(r"\d", data.password):
        raise HTTPException(status_code=400, detail="Password must contain digit")
    
    # Check if user already exists
    existing_user = await db.get_user_by_email(data.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    existing_username = await db.get_user_by_username(data.username)
    if existing_username:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Hash password
    password_hash = pwd_context.hash(data.password)
    
    # Create user
    user = await db.create_user(
        email=data.email,
        username=data.username,
        password_hash=password_hash,
        first_name=data.first_name,
        last_name=data.last_name
    )
    
    # Assign default role
    await db.assign_role(user.id, "CUSTOMER")
    
    # Publish event
    event = UserRegisteredEvent(
        user_id=str(user.id),
        email=user.email
    )
    publisher.publish("user.events", "user.registered", event)
    
    # Generate verification token
    verification_token = await db.create_email_verification_token(user.id)
    
    # Send verification email (async via event)
    notification_event = SendEmailEvent(
        to=user.email,
        template="email_verification",
        data={"verification_token": verification_token}
    )
    publisher.publish("notification.events", "email.send", notification_event)
    
    return RegisterResponse(
        user_id=str(user.id),
        email=user.email,
        message="Registration successful. Please check your email for verification."
    )
```

### 3.2. User Login

```python
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    """
    User login
    
    1. Validate credentials
    2. Check if email verified
    3. Generate JWT tokens
    4. Store refresh token in database
    5. Return tokens
    """
    
    # Get user by email
    user = await db.get_user_by_email(data.email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not pwd_context.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    
    # Check if email is verified (optional - can be warning instead of blocking)
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email first")
    
    # Get user roles and permissions
    roles = await db.get_user_roles(user.id)
    permissions = await db.get_user_permissions(user.id)
    
    # Generate access token
    access_token = jwt_manager.create_access_token(
        user_id=str(user.id),
        email=user.email,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    # Generate refresh token
    refresh_token, token_id = jwt_manager.create_refresh_token(str(user.id))
    
    # Store refresh token in database
    await db.store_refresh_token(
        token_id=token_id,
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + jwt_manager.refresh_token_expire
    )
    
    # Publish login event
    event = UserLoggedInEvent(user_id=str(user.id), email=user.email)
    publisher.publish("user.events", "user.logged_in", event)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=int(jwt_manager.access_token_expire.total_seconds())
    )
```

### 3.3. Token Refresh

```python
class RefreshRequest(BaseModel):
    refresh_token: str

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest):
    """
    Refresh access token
    
    1. Verify refresh token
    2. Check if token is in database (not revoked)
    3. Generate new access token
    4. Optionally rotate refresh token
    """
    
    # Verify refresh token
    try:
        payload = jwt_manager.verify_token(data.refresh_token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))
    
    # Check token type
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    
    # Check if token exists in database and not expired
    token_record = await db.get_refresh_token(payload["token_id"])
    if not token_record:
        raise HTTPException(status_code=401, detail="Token not found or revoked")
    
    if token_record.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401, detail="Refresh token expired")
    
    # Get user
    user = await db.get_user_by_id(payload["user_id"])
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    
    # Get user roles and permissions
    roles = await db.get_user_roles(user.id)
    permissions = await db.get_user_permissions(user.id)
    
    # Generate new access token
    new_access_token = jwt_manager.create_access_token(
        user_id=str(user.id),
        email=user.email,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    # Optional: Rotate refresh token (more secure)
    # new_refresh_token, new_token_id = jwt_manager.create_refresh_token(str(user.id))
    # await db.revoke_refresh_token(payload["token_id"])
    # await db.store_refresh_token(new_token_id, user.id, new_refresh_token, ...)
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=data.refresh_token,  # or new_refresh_token if rotating
        token_type="bearer",
        expires_in=int(jwt_manager.access_token_expire.total_seconds())
    )
```

### 3.4. Logout

```python
@router.post("/logout")
async def logout(refresh_token: str, current_user: dict = Depends(get_current_user)):
    """
    Logout user
    
    1. Revoke refresh token from database
    2. Add access token to blacklist (Redis)
    """
    
    # Decode refresh token to get token_id
    try:
        payload = jwt_manager.verify_token(refresh_token)
        token_id = payload.get("token_id")
        
        # Revoke refresh token
        await db.revoke_refresh_token(token_id)
    except:
        pass  # Silent fail if token invalid
    
    # Add access token to blacklist (Redis)
    access_token = current_user["_raw_token"]  # Store in dependency
    await redis.setex(
        f"blacklist:{access_token}",
        int(jwt_manager.access_token_expire.total_seconds()),
        "1"
    )
    
    return {"message": "Logged out successfully"}
```

---

## 4. Authorization (RBAC)

### 4.1. Roles & Permissions

**Predefined Roles**:

| Role | Description | Permissions |
|------|-------------|-------------|
| **ADMIN** | System administrator | All permissions (`*:*`) |
| **SELLER** | Product seller | `product:*`, `order:read`, `inventory:*` |
| **CUSTOMER** | Regular customer | `order:create`, `order:read`, `cart:*`, `review:create` |
| **GUEST** | Unauthenticated user | `product:read`, `category:read` |

**Permission Format**: `resource:action`
- Examples: `product:create`, `order:read`, `user:update`, `admin:access`

### 4.2. Database Schema (Already defined in microservices-breakdown.md)

```sql
-- Roles, Permissions, User Roles, Role Permissions tables
```

### 4.3. Permission Check Middleware

```python
# services/auth/dependencies.py
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Extract and validate JWT from Authorization header
    """
    token = credentials.credentials
    
    # Check if token is blacklisted
    is_blacklisted = await redis.exists(f"blacklist:{token}")
    if is_blacklisted:
        raise HTTPException(status_code=401, detail="Token has been revoked")
    
    # Verify token
    try:
        payload = jwt_manager.verify_token(token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))
    
    # Check token type
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    
    # Store raw token for logout
    payload["_raw_token"] = token
    
    return payload

def require_roles(allowed_roles: List[str]):
    """
    Dependency to check if user has required role
    """
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_roles = current_user.get("roles", [])
        
        # Admin has access to everything
        if "ADMIN" in user_roles:
            return current_user
        
        # Check if user has any of the allowed roles
        if not any(role in user_roles for role in allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(allowed_roles)}"
            )
        
        return current_user
    
    return role_checker

def require_permissions(required_permissions: List[str]):
    """
    Dependency to check if user has required permissions
    """
    def permission_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_permissions = current_user.get("permissions", [])
        
        # Check wildcard permission (admin)
        if "*:*" in user_permissions:
            return current_user
        
        # Check each required permission
        for perm in required_permissions:
            # Check exact match
            if perm in user_permissions:
                continue
            
            # Check wildcard match (e.g., "product:*" covers "product:read")
            resource, action = perm.split(":")
            wildcard = f"{resource}:*"
            if wildcard in user_permissions:
                continue
            
            # Permission not found
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {perm}"
            )
        
        return current_user
    
    return permission_checker

# Usage in routes
@router.post("/products", dependencies=[Depends(require_roles(["SELLER", "ADMIN"]))])
async def create_product(data: ProductCreate):
    """Only sellers and admins can create products"""
    pass

@router.delete("/products/{id}", dependencies=[Depends(require_permissions(["product:delete"]))])
async def delete_product(id: str):
    """Requires specific permission"""
    pass

@router.get("/admin/dashboard", dependencies=[Depends(require_roles(["ADMIN"]))])
async def admin_dashboard():
    """Admin only"""
    pass
```

### 4.4. Row-Level Security

Đảm bảo user chỉ có thể access data của chính họ:

```python
@router.get("/orders")
async def get_user_orders(current_user: dict = Depends(get_current_user)):
    """User can only see their own orders"""
    user_id = current_user["user_id"]
    
    # Filter by user_id
    orders = await db.get_orders(user_id=user_id)
    return orders

@router.get("/orders/{order_id}")
async def get_order_detail(order_id: str, current_user: dict = Depends(get_current_user)):
    """User can only see their own order"""
    order = await db.get_order(order_id)
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check ownership (unless admin)
    if "ADMIN" not in current_user["roles"] and str(order.user_id) != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to view this order")
    
    return order
```

---

## 5. Service-to-Service Authentication

### 5.1. Internal API Keys

Mỗi service có một API key để authenticate với nhau:

```python
# services/order/internal_auth.py
from fastapi import Header, HTTPException

INTERNAL_API_KEY = settings.INTERNAL_API_KEY  # From environment

async def verify_internal_request(
    x_api_key: str = Header(None),
    x_service_name: str = Header(None)
):
    """
    Verify internal service-to-service request
    """
    if not x_api_key or x_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    if not x_service_name:
        raise HTTPException(status_code=400, detail="Service name required")
    
    return {"service_name": x_service_name}

# Usage
@router.post("/internal/orders/update-status")
async def internal_update_order_status(
    data: OrderStatusUpdate,
    auth: dict = Depends(verify_internal_request)
):
    """Internal endpoint for service-to-service calls"""
    # Only accessible with valid API key
    pass
```

### 5.2. mTLS (Mutual TLS) for gRPC

```python
# gRPC with TLS
import grpc
from grpc import ssl_channel_credentials

# Server
server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

# Load certificates
with open('server.crt', 'rb') as f:
    server_cert = f.read()
with open('server.key', 'rb') as f:
    server_key = f.read()
with open('ca.crt', 'rb') as f:
    ca_cert = f.read()

# Create SSL credentials
server_credentials = grpc.ssl_server_credentials(
    [(server_key, server_cert)],
    root_certificates=ca_cert,
    require_client_auth=True
)

server.add_secure_port('[::]:50051', server_credentials)

# Client
with open('client.crt', 'rb') as f:
    client_cert = f.read()
with open('client.key', 'rb') as f:
    client_key = f.read()
with open('ca.crt', 'rb') as f:
    ca_cert = f.read()

credentials = grpc.ssl_channel_credentials(
    root_certificates=ca_cert,
    private_key=client_key,
    certificate_chain=client_cert
)

channel = grpc.secure_channel('service:50051', credentials)
```

---

## 6. Security Best Practices

### 6.1. Password Security

```python
# Use bcrypt with sufficient rounds
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Higher = more secure but slower
)

# Password validation
def validate_password_strength(password: str):
    """
    Validate password meets security requirements
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    
    if len(password) > 128:
        return False, "Password too long"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain uppercase letter"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain lowercase letter"
    
    if not re.search(r"\d", password):
        return False, "Password must contain digit"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain special character"
    
    # Check against common passwords
    common_passwords = ["password", "123456", "qwerty", ...]
    if password.lower() in common_passwords:
        return False, "Password is too common"
    
    return True, "Password is valid"
```

### 6.2. Rate Limiting for Auth Endpoints

```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter

# Initialize (in startup)
@app.on_event("startup")
async def startup():
    await FastAPILimiter.init(redis)

# Apply to login endpoint
@router.post(
    "/login",
    dependencies=[Depends(RateLimiter(times=5, seconds=60))]  # 5 attempts per minute
)
async def login(data: LoginRequest):
    pass

# Custom rate limiter with user ID
async def rate_limit_by_user(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    key = f"rate_limit:user:{user_id}"
    
    # Increment counter
    count = await redis.incr(key)
    
    if count == 1:
        await redis.expire(key, 60)  # 1 minute window
    
    if count > 100:  # 100 requests per minute
        raise HTTPException(status_code=429, detail="Too many requests")
```

### 6.3. Token Security

```python
# 1. Use strong secret key
SECRET_KEY = secrets.token_urlsafe(32)  # 256 bits

# 2. Always verify token signature
# 3. Check token expiration
# 4. Validate token type (access vs refresh)
# 5. Implement token blacklist (Redis)
# 6. Use short expiration for access tokens
# 7. Store refresh tokens in database for revocation
# 8. Rotate refresh tokens on use (optional)
# 9. Implement token refresh endpoint
# 10. Clear tokens on logout
```

### 6.4. HTTPS Only

```python
# Force HTTPS in production
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

if settings.ENVIRONMENT == "production":
    app.add_middleware(HTTPSRedirectMiddleware)

# Set secure cookie flags
@router.post("/login")
async def login(response: Response):
    # Set cookies (if using cookie-based auth)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,  # Prevent XSS
        secure=True,    # HTTPS only
        samesite="lax", # CSRF protection
        max_age=1800    # 30 minutes
    )
```

### 6.5. Input Validation & Sanitization

```python
from pydantic import BaseModel, validator, EmailStr
import bleach

class UserInput(BaseModel):
    name: str
    email: EmailStr
    bio: str
    
    @validator('name')
    def validate_name(cls, v):
        # Remove HTML tags
        clean_name = bleach.clean(v, strip=True)
        
        # Check length
        if len(clean_name) < 2 or len(clean_name) > 100:
            raise ValueError("Name must be 2-100 characters")
        
        return clean_name
    
    @validator('bio')
    def validate_bio(cls, v):
        # Allow some HTML but sanitize
        allowed_tags = ['b', 'i', 'u', 'p', 'br']
        clean_bio = bleach.clean(v, tags=allowed_tags, strip=True)
        return clean_bio
```

---

## 7. OAuth2 Integration (Google, Facebook)

```python
# services/auth/oauth.py
from authlib.integrations.starlette_client import OAuth
from starlette.config import Config

config = Config('.env')
oauth = OAuth(config)

# Register Google OAuth
oauth.register(
    name='google',
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

@router.get('/auth/google/login')
async def google_login(request: Request):
    """Redirect to Google login"""
    redirect_uri = request.url_for('google_callback')
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.get('/auth/google/callback')
async def google_callback(request: Request):
    """Handle Google OAuth callback"""
    try:
        token = await oauth.google.authorize_access_token(request)
        user_info = token.get('userinfo')
        
        # Check if user exists
        user = await db.get_user_by_email(user_info['email'])
        
        if not user:
            # Create new user
            user = await db.create_user(
                email=user_info['email'],
                username=user_info['email'].split('@')[0],
                password_hash=None,  # OAuth users don't have password
                first_name=user_info.get('given_name'),
                last_name=user_info.get('family_name'),
                is_verified=True,  # Email verified by Google
                oauth_provider='google',
                oauth_id=user_info['sub']
            )
            
            await db.assign_role(user.id, "CUSTOMER")
        
        # Generate JWT tokens
        roles = await db.get_user_roles(user.id)
        permissions = await db.get_user_permissions(user.id)
        
        access_token = jwt_manager.create_access_token(
            user_id=str(user.id),
            email=user.email,
            username=user.username,
            roles=roles,
            permissions=permissions
        )
        
        refresh_token, token_id = jwt_manager.create_refresh_token(str(user.id))
        
        # Store refresh token
        await db.store_refresh_token(token_id, user.id, refresh_token, ...)
        
        # Redirect to frontend with tokens
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL}/auth/callback?access_token={access_token}&refresh_token={refresh_token}"
        )
    
    except Exception as e:
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/login?error=oauth_failed")
```

---

## 8. Two-Factor Authentication (2FA)

```python
# services/auth/two_factor.py
import pyotp
import qrcode
from io import BytesIO
import base64

@router.post("/auth/2fa/enable")
async def enable_2fa(current_user: dict = Depends(get_current_user)):
    """
    Enable 2FA for user
    """
    user_id = current_user["user_id"]
    
    # Generate secret
    secret = pyotp.random_base32()
    
    # Save secret to database (encrypted)
    await db.save_2fa_secret(user_id, secret)
    
    # Generate QR code
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(
        name=current_user["email"],
        issuer_name="E-Commerce Platform"
    )
    
    # Create QR code image
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    qr_code_base64 = base64.b64encode(buffered.getvalue()).decode()
    
    return {
        "secret": secret,
        "qr_code": f"data:image/png;base64,{qr_code_base64}"
    }

@router.post("/auth/2fa/verify")
async def verify_2fa_code(
    code: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Verify 2FA code
    """
    user_id = current_user["user_id"]
    
    # Get user's 2FA secret
    secret = await db.get_2fa_secret(user_id)
    if not secret:
        raise HTTPException(status_code=400, detail="2FA not enabled")
    
    # Verify code
    totp = pyotp.TOTP(secret)
    if not totp.verify(code, valid_window=1):  # Allow 1 time step before/after
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
    
    # Mark 2FA as verified for this session
    await db.mark_2fa_verified(user_id)
    
    return {"message": "2FA verified successfully"}

# Update login flow to require 2FA
@router.post("/login")
async def login(data: LoginRequest):
    # ... existing login logic ...
    
    # Check if user has 2FA enabled
    if user.two_factor_enabled:
        # Don't return full tokens yet
        # Return temp token that requires 2FA verification
        temp_token = jwt_manager.create_temp_token(user.id)
        return {
            "requires_2fa": True,
            "temp_token": temp_token
        }
    
    # Normal flow if no 2FA
    return TokenResponse(...)
```

---

## 9. Summary

### Authentication Flow
1. **Register** → Email verification → User created
2. **Login** → Credentials validated → JWT tokens issued
3. **Authenticated Request** → Token validated → Request processed
4. **Token Refresh** → Refresh token validated → New access token issued
5. **Logout** → Tokens revoked → Session ended

### Authorization Model
- **RBAC**: Roles (ADMIN, SELLER, CUSTOMER) with permissions
- **Row-Level Security**: Users can only access their own data
- **Permission Checks**: Via FastAPI dependencies

### Security Measures
- ✅ JWT with short expiration
- ✅ Refresh token rotation
- ✅ Token blacklist (Redis)
- ✅ Password hashing (bcrypt)
- ✅ Rate limiting
- ✅ HTTPS enforcement
- ✅ Input validation & sanitization
- ✅ OAuth2 integration
- ✅ 2FA support
- ✅ CORS configuration
- ✅ Service-to-service auth (API keys, mTLS)

