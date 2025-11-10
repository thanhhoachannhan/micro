"""Product routes"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models.product import Product, Category
from schemas.product import ProductCreate, ProductResponse, CategoryCreate, CategoryResponse

router = APIRouter()

@router.get("/", response_model=list[ProductResponse])
async def list_products(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.is_active == True).limit(50))
    products = result.scalars().all()
    return [ProductResponse(
        id=str(p.id), name=p.name, description=p.description,
        sku=p.sku, price=p.price, stock=p.stock, is_active=p.is_active, image_url=p.image_url
    ) for p in products]

@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(data: ProductCreate, db: AsyncSession = Depends(get_db)):
    product = Product(
        name=data.name,
        description=data.description,
        sku=data.sku,
        slug=data.sku.lower().replace(" ", "-"),
        price=data.price,
        stock=data.stock,
        category_id=data.category_id if data.category_id else None
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return ProductResponse(
        id=str(product.id), name=product.name, description=product.description,
        sku=product.sku, price=product.price, stock=product.stock, 
        is_active=product.is_active, image_url=product.image_url
    )

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(404, "Product not found")
    return ProductResponse(
        id=str(product.id), name=product.name, description=product.description,
        sku=product.sku, price=product.price, stock=product.stock,
        is_active=product.is_active, image_url=product.image_url
    )

@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Category))
    cats = result.scalars().all()
    return [CategoryResponse(id=str(c.id), name=c.name, slug=c.slug) for c in cats]

@router.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(data: CategoryCreate, db: AsyncSession = Depends(get_db)):
    cat = Category(name=data.name, slug=data.slug)
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return CategoryResponse(id=str(cat.id), name=cat.name, slug=cat.slug)

