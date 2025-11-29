from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.schemas import MedicineResponse, MedicineListResponse, CategoryResponse
from app.models import Medicine, Category

router = APIRouter(prefix="/api/medicine", tags=["Medicine"])

@router.get("", response_model=MedicineListResponse)
async def get_medicines(
    search: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Получение списка лекарств с фильтрацией"""
    query = db.query(Medicine)
    
    if search:
        query = query.filter(Medicine.name.ilike(f"%{search}%"))
    
    if category_id:
        query = query.filter(Medicine.category_id == category_id)
    
    total = query.count()
    items = query.offset(offset).limit(limit).all()
    
    return {
        "items": items,
        "total": total
    }

@router.get("/popular", response_model=List[MedicineResponse])
async def get_popular_medicines(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Получение популярных лекарств"""
    # В реальном проекте здесь была бы логика по статистике заказов
    medicines = db.query(Medicine).limit(limit).all()
    return medicines

@router.get("/{medicine_id}", response_model=MedicineResponse)
async def get_medicine(medicine_id: int, db: Session = Depends(get_db)):
    """Получение информации о конкретном лекарстве"""
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if not medicine:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Medicine not found")
    return medicine


# Роуты для категорий
categories_router = APIRouter(prefix="/api/categories", tags=["Categories"])

@categories_router.get("", response_model=List[CategoryResponse])
async def get_categories(db: Session = Depends(get_db)):
    """Получение всех категорий"""
    categories = db.query(Category).all()
    return categories