from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import MedicineCreate, MedicineResponse, CategoryCreate, CategoryResponse
from app.models import Medicine, Category

router = APIRouter(prefix="/api/admin", tags=["Admin"])

# В реальном проекте здесь должна быть проверка прав администратора
# Для MVP упрощаем

@router.post("/medicine", response_model=MedicineResponse)
async def create_medicine(
    medicine_data: MedicineCreate,
    db: Session = Depends(get_db)
):
    """Добавление нового лекарства"""
    # Проверяем существование категории
    category = db.query(Category).filter(Category.id == medicine_data.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    medicine = Medicine(**medicine_data.dict())
    db.add(medicine)
    db.commit()
    db.refresh(medicine)
    
    return medicine

@router.patch("/medicine/{medicine_id}", response_model=MedicineResponse)
async def update_medicine(
    medicine_id: int,
    medicine_data: MedicineCreate,
    db: Session = Depends(get_db)
):
    """Обновление информации о лекарстве"""
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")
    
    for key, value in medicine_data.dict().items():
        setattr(medicine, key, value)
    
    db.commit()
    db.refresh(medicine)
    return medicine

@router.delete("/medicine/{medicine_id}")
async def delete_medicine(
    medicine_id: int,
    db: Session = Depends(get_db)
):
    """Удаление лекарства"""
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")
    
    db.delete(medicine)
    db.commit()
    return {"success": True}

@router.post("/categories", response_model=CategoryResponse)
async def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db)
):
    """Создание новой категории"""
    category = Category(name=category_data.name)
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return category