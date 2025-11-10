"""User schemas"""

from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


class UserProfileResponse(BaseModel):
    """User profile response"""
    user_id: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    
    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    """User profile update"""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    bio: Optional[str] = None


class AddressCreate(BaseModel):
    """Address creation"""
    label: Optional[str] = None
    recipient_name: str
    phone: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: str
    is_default: bool = False


class AddressResponse(BaseModel):
    """Address response"""
    id: str
    user_id: str
    label: Optional[str]
    recipient_name: str
    phone: str
    address_line1: str
    city: str
    country: str
    is_default: bool
    
    class Config:
        from_attributes = True

