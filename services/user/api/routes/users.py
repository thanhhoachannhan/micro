"""User routes"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging

from database import get_db
from models.user_profile import UserProfile, Address
from schemas.user import UserProfileResponse, UserProfileUpdate, AddressCreate, AddressResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{user_id}", response_model=UserProfileResponse)
async def get_user_profile(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get user profile"""
    stmt = select(UserProfile).where(UserProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Auto-create empty profile if not exists
        profile = UserProfile(user_id=user_id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    
    return UserProfileResponse(
        user_id=str(profile.user_id),
        first_name=profile.first_name,
        last_name=profile.last_name,
        phone=profile.phone,
        avatar_url=profile.avatar_url
    )


@router.put("/{user_id}", response_model=UserProfileResponse)
async def update_user_profile(
    user_id: str,
    data: UserProfileUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update user profile"""
    stmt = select(UserProfile).where(UserProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Create new profile
        profile = UserProfile(user_id=user_id)
        db.add(profile)
    
    # Update fields
    for field, value in data.dict(exclude_unset=True).items():
        setattr(profile, field, value)
    
    await db.commit()
    await db.refresh(profile)
    
    return UserProfileResponse(
        user_id=str(profile.user_id),
        first_name=profile.first_name,
        last_name=profile.last_name,
        phone=profile.phone,
        avatar_url=profile.avatar_url
    )


@router.get("/{user_id}/addresses", response_model=list[AddressResponse])
async def get_user_addresses(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get user addresses"""
    stmt = select(Address).where(Address.user_id == user_id)
    result = await db.execute(stmt)
    addresses = result.scalars().all()
    
    return [
        AddressResponse(
            id=str(addr.id),
            user_id=str(addr.user_id),
            label=addr.label,
            recipient_name=addr.recipient_name,
            phone=addr.phone,
            address_line1=addr.address_line1,
            city=addr.city,
            country=addr.country,
            is_default=addr.is_default
        )
        for addr in addresses
    ]


@router.post("/{user_id}/addresses", response_model=AddressResponse)
async def create_address(
    user_id: str,
    data: AddressCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create new address"""
    address = Address(
        user_id=user_id,
        **data.dict()
    )
    
    db.add(address)
    await db.commit()
    await db.refresh(address)
    
    return AddressResponse(
        id=str(address.id),
        user_id=str(address.user_id),
        label=address.label,
        recipient_name=address.recipient_name,
        phone=address.phone,
        address_line1=address.address_line1,
        city=address.city,
        country=address.country,
        is_default=address.is_default
    )

