"""
Authentication routes
"""

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from database import get_db
from models.user import User, Role, UserRole, RefreshToken
from schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse, RefreshRequest
from core.security import jwt_manager, hash_password, verify_password
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Register new user
    """
    logger.info(f"Registration attempt for email: {data.email}")
    
    # Check if email exists
    stmt = select(User).where(User.email == data.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username exists
    stmt = select(User).where(User.username == data.username)
    result = await db.execute(stmt)
    existing_username = result.scalar_one_or_none()
    
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create user
    user = User(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
        is_active=True,
        is_verified=False  # Email verification can be added later
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Assign default role (CUSTOMER)
    stmt = select(Role).where(Role.name == "CUSTOMER")
    result = await db.execute(stmt)
    customer_role = result.scalar_one_or_none()
    
    if customer_role:
        user_role = UserRole(user_id=user.id, role_id=customer_role.id)
        db.add(user_role)
        await db.commit()
    
    logger.info(f"User registered successfully: {user.id}")
    
    return UserResponse(
        id=str(user.id),  # Convert UUID to string
        email=user.email,
        username=user.username,
        is_active=user.is_active,
        is_verified=user.is_verified,
        roles=["CUSTOMER"]
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """
    User login
    """
    logger.info(f"Login attempt for: {data.email}")
    
    # Get user
    stmt = select(User).where(User.email == data.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    # Get user roles
    stmt = select(Role).join(UserRole).where(UserRole.user_id == user.id)
    result = await db.execute(stmt)
    roles = [role.name for role in result.scalars().all()]
    
    # Get permissions (simplified - can be expanded)
    permissions = []
    if "ADMIN" in roles:
        permissions = ["*:*"]
    elif "CUSTOMER" in roles:
        permissions = ["order:create", "order:read", "cart:manage", "review:create"]
    
    # Generate tokens
    access_token = jwt_manager.create_access_token(
        user_id=str(user.id),
        email=user.email,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    refresh_token, token_id = jwt_manager.create_refresh_token(str(user.id))
    
    # Store refresh token
    refresh_token_record = RefreshToken(
        id=token_id,
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + jwt_manager.refresh_token_expire
    )
    db.add(refresh_token_record)
    await db.commit()
    
    logger.info(f"User logged in successfully: {user.id}")
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=int(jwt_manager.access_token_expire.total_seconds())
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """
    Refresh access token
    """
    # Verify refresh token
    try:
        payload = jwt_manager.verify_token(data.refresh_token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    
    # Check token type
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type"
        )
    
    # Check if token exists in database
    stmt = select(RefreshToken).where(RefreshToken.id == payload["token_id"])
    result = await db.execute(stmt)
    token_record = result.scalar_one_or_none()
    
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token not found or revoked"
        )
    
    # Check expiration
    if token_record.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired"
        )
    
    # Get user
    stmt = select(User).where(User.id == token_record.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Get roles and permissions
    stmt = select(Role).join(UserRole).where(UserRole.user_id == user.id)
    result = await db.execute(stmt)
    roles = [role.name for role in result.scalars().all()]
    
    permissions = []
    if "ADMIN" in roles:
        permissions = ["*:*"]
    elif "CUSTOMER" in roles:
        permissions = ["order:create", "order:read", "cart:manage"]
    
    # Generate new access token
    new_access_token = jwt_manager.create_access_token(
        user_id=str(user.id),
        email=user.email,
        username=user.username,
        roles=roles,
        permissions=permissions
    )
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=data.refresh_token,
        token_type="bearer",
        expires_in=int(jwt_manager.access_token_expire.total_seconds())
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info():
    """Get current user information (requires authentication)"""
    # TODO: Implement after adding auth dependency
    return {"message": "Not implemented yet"}
