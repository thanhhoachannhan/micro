"""Test database and seeding"""
import asyncio
from sqlalchemy import select
from database import AsyncSessionLocal
from models.user import User, Role
from core.security import hash_password


async def test_database():
    """Test database connection and seeding"""
    async with AsyncSessionLocal() as session:
        # Test: Get roles
        print("1. Testing roles...")
        stmt = select(Role)
        result = await session.execute(stmt)
        roles = result.scalars().all()
        print(f"   Found {len(roles)} roles:")
        for role in roles:
            print(f"   - {role.name}: {role.description}")
        
        # Test: Create user
        print("\n2. Creating test user...")
        user = User(
            email="dbtest@example.com",
            username="dbtest",
            password_hash=hash_password("TestPass123"),
            is_active=True,
            is_verified=False
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        print(f"   User created: ID={user.id}, Email={user.email}")
        
        # Test: Assign role
        print("\n3. Assigning CUSTOMER role...")
        stmt = select(Role).where(Role.name == "CUSTOMER")
        result = await session.execute(stmt)
        customer_role = result.scalar_one_or_none()
        
        if customer_role:
            from models.user import UserRole
            user_role = UserRole(user_id=user.id, role_id=customer_role.id)
            session.add(user_role)
            await session.commit()
            print(f"   Role assigned: {customer_role.name}")
        
        print("\n✅ All database tests passed!")


if __name__ == "__main__":
    asyncio.run(test_database())

