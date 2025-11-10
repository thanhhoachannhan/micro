"""
Seed initial roles and permissions for Auth Service
"""

import asyncio
import sys
import os

# Add auth service to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/auth"))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import AsyncSessionLocal
from models.user import Role, Permission, RolePermission


async def seed_roles():
    """Seed default roles"""
    async with AsyncSessionLocal() as session:
        # Check if roles exist
        stmt = select(Role)
        result = await session.execute(stmt)
        existing_roles = result.scalars().all()
        
        if existing_roles:
            print("Roles already exist, skipping...")
            return
        
        # Create roles
        roles_data = [
            {"name": "ADMIN", "description": "System administrator"},
            {"name": "SELLER", "description": "Product seller"},
            {"name": "CUSTOMER", "description": "Regular customer"},
        ]
        
        roles = []
        for role_data in roles_data:
            role = Role(**role_data)
            session.add(role)
            roles.append(role)
        
        await session.commit()
        print(f"Created {len(roles)} roles")


async def seed_permissions():
    """Seed default permissions"""
    async with AsyncSessionLocal() as session:
        # Check if permissions exist
        stmt = select(Permission)
        result = await session.execute(stmt)
        existing_perms = result.scalars().all()
        
        if existing_perms:
            print("Permissions already exist, skipping...")
            return
        
        # Create permissions
        permissions_data = [
            # User permissions
            {"name": "user:create", "resource": "user", "action": "create"},
            {"name": "user:read", "resource": "user", "action": "read"},
            {"name": "user:update", "resource": "user", "action": "update"},
            {"name": "user:delete", "resource": "user", "action": "delete"},
            
            # Product permissions
            {"name": "product:create", "resource": "product", "action": "create"},
            {"name": "product:read", "resource": "product", "action": "read"},
            {"name": "product:update", "resource": "product", "action": "update"},
            {"name": "product:delete", "resource": "product", "action": "delete"},
            
            # Order permissions
            {"name": "order:create", "resource": "order", "action": "create"},
            {"name": "order:read", "resource": "order", "action": "read"},
            {"name": "order:update", "resource": "order", "action": "update"},
            
            # Cart permissions
            {"name": "cart:manage", "resource": "cart", "action": "manage"},
            
            # Review permissions
            {"name": "review:create", "resource": "review", "action": "create"},
            {"name": "review:update", "resource": "review", "action": "update"},
            
            # Admin permissions
            {"name": "*:*", "resource": "*", "action": "*"},
        ]
        
        permissions = []
        for perm_data in permissions_data:
            perm = Permission(**perm_data)
            session.add(perm)
            permissions.append(perm)
        
        await session.commit()
        print(f"Created {len(permissions)} permissions")
        
        # Assign permissions to roles
        await assign_permissions_to_roles(session)


async def assign_permissions_to_roles(session: AsyncSession):
    """Assign permissions to roles"""
    # Get roles
    stmt = select(Role).where(Role.name == "ADMIN")
    result = await session.execute(stmt)
    admin_role = result.scalar_one()
    
    stmt = select(Role).where(Role.name == "CUSTOMER")
    result = await session.execute(stmt)
    customer_role = result.scalar_one()
    
    # Get permissions
    stmt = select(Permission)
    result = await session.execute(stmt)
    all_permissions = result.scalars().all()
    
    # Admin gets all permissions
    for perm in all_permissions:
        if perm.name == "*:*":
            role_perm = RolePermission(role_id=admin_role.id, permission_id=perm.id)
            session.add(role_perm)
            break
    
    # Customer gets basic permissions
    customer_perms = ["product:read", "order:create", "order:read", "cart:manage", "review:create"]
    for perm in all_permissions:
        if perm.name in customer_perms:
            role_perm = RolePermission(role_id=customer_role.id, permission_id=perm.id)
            session.add(role_perm)
    
    await session.commit()
    print("Assigned permissions to roles")


async def main():
    """Run all seed functions"""
    print("Seeding Auth database...")
    await seed_roles()
    await seed_permissions()
    print("Seeding complete!")


if __name__ == "__main__":
    asyncio.run(main())

