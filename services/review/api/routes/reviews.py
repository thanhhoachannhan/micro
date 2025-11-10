from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from database import get_db
from models.review import Review
from typing import List
import uuid

router = APIRouter()

class ReviewCreate(BaseModel):
    product_id: str
    user_id: str
    rating: int  # 1-5
    comment: str = ""

class ReviewResponse(BaseModel):
    id: str
    product_id: str
    user_id: str
    rating: int
    comment: str

class RatingStats(BaseModel):
    product_id: str
    average_rating: float
    total_reviews: int

@router.post("/", response_model=ReviewResponse, status_code=201)
async def create_review(data: ReviewCreate, db: AsyncSession = Depends(get_db)):
    """Submit a review"""
    if data.rating < 1 or data.rating > 5:
        raise HTTPException(400, "Rating must be between 1 and 5")
    
    review = Review(
        product_id=data.product_id,
        user_id=data.user_id,
        rating=data.rating,
        comment=data.comment
    )
    db.add(review)
    await db.commit()
    await db.refresh(review)
    
    return ReviewResponse(
        id=str(review.id),
        product_id=str(review.product_id),
        user_id=str(review.user_id),
        rating=review.rating,
        comment=review.comment
    )

@router.get("/product/{product_id}", response_model=List[ReviewResponse])
async def get_product_reviews(product_id: str, db: AsyncSession = Depends(get_db)):
    """Get all reviews for a product"""
    stmt = select(Review).where(Review.product_id == product_id)
    result = await db.execute(stmt)
    reviews = result.scalars().all()
    
    return [ReviewResponse(
        id=str(r.id),
        product_id=str(r.product_id),
        user_id=str(r.user_id),
        rating=r.rating,
        comment=r.comment
    ) for r in reviews]

@router.get("/product/{product_id}/stats", response_model=RatingStats)
async def get_rating_stats(product_id: str, db: AsyncSession = Depends(get_db)):
    """Get rating statistics for a product"""
    stmt = select(
        func.avg(Review.rating).label('avg'),
        func.count(Review.id).label('count')
    ).where(Review.product_id == product_id)
    
    result = await db.execute(stmt)
    row = result.first()
    
    avg = float(row.avg) if row.avg else 0.0
    count = row.count if row.count else 0
    
    return RatingStats(
        product_id=product_id,
        average_rating=round(avg, 2),
        total_reviews=count
    )

