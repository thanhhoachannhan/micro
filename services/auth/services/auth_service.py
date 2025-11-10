"""
Auth Service

Business logic for authentication and authorization.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional, List, Tuple
from datetime import datetime, timedelta
from uuid import UUID
import logging

from models.user import User, Role, Permission, UserRole, RolePermission, RefreshToken
from core.security import PasswordManager, JWTManager
from core.config import settings

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.password_manager = PasswordManager()
        self.jwt_manager = JWTManager(
            secret_key=settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
            access_token_expire_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
            refresh_token_expire_days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    async def register_user(
        self,
        email: str,
        username: str,
        password: str
    ) -> User:
        """Register a new user"""
        # Check if user exists
        existing_user = await self.get_user_by_email(email)
        if existing_user:
            raise ValueError("Email already registered")
        
        existing_username = await self.get_user_by_username(username)
        if existing_username:
            raise ValueError("Username already taken")
        
        # Hash password
        password_hash = self.password_manager.hash_password(password)
        
        # Create user
        user = User(
            email=email,
            username=username,
            password_hash=password_hash
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        # Assign default CUSTOMER role
        await self.assign_role_to_user(user.id, "CUSTOMER")
        
        logger.info(f"User registered: {user.id} ({email})")
        return user
    
    async def login_user(
        self,
        email: str,
        password: str
    ) -> Tuple[str, str, int]:
        """
        Login user
        
        Returns: (access_token, refresh_token, expires_in)
        """
        # Get user
        user = await self.get_user_by_email(email)
        if not user:
            raise ValueError("Invalid email or password")
        
        # Verify password
        if not self.password_manager.verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        
        # Check if active
        if not user.is_active:
            raise ValueError("Account is deactivated")
        
        # Get roles and permissions
        roles = await self.get_user_roles(user.id)
        permissions = await self.get_user_permissions(user.id)
        
        # Generate tokens
        access_token = self.jwt_manager.create_access_token(
            user_id=str(user.id),
            email=user.email,
            username=user.username,
            roles=roles,
            permissions=permissions
        )
        
        refresh_token, token_id = self.jwt_manager.create_refresh_token(str(user.id))
        
        # Store refresh token
        await self.store_refresh_token(
            user_id=user.id,
            token=refresh_token,
            token_id=token_id
        )
        
        expires_in = int(self.jwt_manager.access_token_expire.total_seconds())
        
        logger.info(f"User logged in: {user.id} ({email})")
        return access_token, refresh_token, expires_in
    
    async def refresh_access_token(self, refresh_token: str) -> Tuple[str, str, int]:
        """
        Refresh access token
        
        Returns: (new_access_token, refresh_token, expires_in)
        """
        # Verify refresh token
        try:
            payload = self.jwt_manager.verify_token(refresh_token)
        except Exception as e:
            raise ValueError(str(e))
        
        # Check token type
        if payload.get("type") != "refresh":
            raise ValueError("Invalid token type")
        
        # Get token from database
        token_record = await self.get_refresh_token(payload["token_id"])
        if not token_record or token_record.revoked:
            raise ValueError("Token not found or revoked")
        
        if token_record.expires_at < datetime.utcnow():
            raise ValueError("Refresh token expired")
        
        # Get user
        user = await self.get_user_by_id(payload["user_id"])
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")
        
        # Get roles and permissions
        roles = await self.get_user_roles(user.id)
        permissions = await self.get_user_permissions(user.id)
        
        # Generate new access token
        new_access_token = self.jwt_manager.create_access_token(
            user_id=str(user.id),
            email=user.email,
            username=user.username,
            roles=roles,
            permissions=permissions
        )
        
        expires_in = int(self.jwt_manager.access_token_expire.total_seconds())
        
        return new_access_token, refresh_token, expires_in
    
    # ==================== Helper Methods ====================
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_roles(self, user_id: UUID) -> List[str]:
        """Get user's role names"""
        stmt = (
            select(Role.name)
            .join(UserRole)
            .where(UserRole.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return [row[0] for row in result.all()]
    
    async def get_user_permissions(self, user_id: UUID) -> List[str]:
        """Get user's permission names"""
        stmt = (
            select(Permission.name)
            .join(RolePermission)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return [row[0] for row in result.all()]
    
    async def assign_role_to_user(self, user_id: UUID, role_name: str):
        """Assign role to user"""
        # Get or create role
        stmt = select(Role).where(Role.name == role_name)
        result = await self.db.execute(stmt)
        role = result.scalar_one_or_none()
        
        if not role:
            # Create default role
            role = Role(name=role_name, description=f"Default {role_name} role")
            self.db.add(role)
            await self.db.commit()
            await self.db.refresh(role)
        
        # Assign role
        user_role = UserRole(user_id=user_id, role_id=role.id)
        self.db.add(user_role)
        await self.db.commit()
    
    async def store_refresh_token(
        self,
        user_id: UUID,
        token: str,
        token_id: str
    ):
        """Store refresh token in database"""
        expires_at = datetime.utcnow() + self.jwt_manager.refresh_token_expire
        
        refresh_token = RefreshToken(
            user_id=user_id,
            token=token,
            token_id=token_id,
            expires_at=expires_at
        )
        
        self.db.add(refresh_token)
        await self.db.commit()
    
    async def get_refresh_token(self, token_id: str) -> Optional[RefreshToken]:
        """Get refresh token by token_id"""
        stmt = select(RefreshToken).where(RefreshToken.token_id == token_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def revoke_refresh_token(self, token_id: str):
        """Revoke refresh token"""
        stmt = select(RefreshToken).where(RefreshToken.token_id == token_id)
        result = await self.db.execute(stmt)
        token = result.scalar_one_or_none()
        
        if token:
            token.revoked = True
            await self.db.commit()

