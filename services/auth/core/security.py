"""
Security utilities for authentication
"""

from datetime import datetime, timedelta
import jwt
from typing import Dict, List, Optional, Tuple
from uuid import uuid4
from passlib.context import CryptContext

from core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class JWTManager:
    """JWT token manager"""
    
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
    
    def create_refresh_token(self, user_id: str) -> Tuple[str, str]:
        """Generate refresh token, returns (token, token_id)"""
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


# Initialize JWT manager
jwt_manager = JWTManager(
    secret_key=settings.JWT_SECRET_KEY,
    access_token_expire_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    refresh_token_expire_days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
)


# Password helpers
def hash_password(password: str) -> str:
    """Hash password (max 72 bytes for bcrypt)"""
    # Ensure password is within bcrypt limit
    if len(password.encode('utf-8')) > 72:
        password = password[:72]
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password"""
    # Ensure password is within bcrypt limit
    if len(plain_password.encode('utf-8')) > 72:
        plain_password = plain_password[:72]
    return pwd_context.verify(plain_password, hashed_password)
