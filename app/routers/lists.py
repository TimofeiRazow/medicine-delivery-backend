from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
from app.database import get_db
from app.schemas import (
    ListCreate, ListResponse, ListDetailResponse, 
    ListItemCreate, ListItemResponse
)
from app.auth import get_current_user
from app.models import User, List as MedicineList, ListItem, Medicine

router = APIRouter(prefix="/api/lists", tags=["Lists"])

@router.get("", response_model=List[ListResponse])
async def get_lists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение всех списков пользователя"""
    lists = db.query(MedicineList).filter(
        MedicineList.user_id == current_user.id
    ).all()
    
    response = []
    for lst in lists:
        # Подсчитываем стоимость всех товаров в списке
        total_price = Decimal(0)
        items = db.query(ListItem).filter(ListItem.list_id == lst.id).all()
        items_count = len(items)
        
        for item in items:
            medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
            if medicine:
                total_price += medicine.price * item.quantity
        
        response.append(ListResponse(
            id=lst.id,
            name=lst.name,
            created_at=lst.created_at,
            total_price=total_price,
            items_count=items_count
        ))
    
    return response

@router.post("", response_model=ListResponse)
async def create_list(
    list_data: ListCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Создание нового списка"""
    new_list = MedicineList(
        user_id=current_user.id,
        name=list_data.name
    )
    db.add(new_list)
    db.commit()
    db.refresh(new_list)
    
    return ListResponse(
        id=new_list.id,
        name=new_list.name,
        created_at=new_list.created_at,
        total_price=Decimal(0),
        items_count=0
    )

@router.get("/{list_id}", response_model=ListDetailResponse)
async def get_list_detail(
    list_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение детальной информации о списке"""
    lst = db.query(MedicineList).filter(
        MedicineList.id == list_id,
        MedicineList.user_id == current_user.id
    ).first()
    
    if not lst:
        raise HTTPException(status_code=404, detail="List not found")
    
    # Получаем товары
    items = []
    list_items = db.query(ListItem).filter(ListItem.list_id == list_id).all()
    
    for item in list_items:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if medicine:
            items.append(ListItemResponse(
                id=item.id,
                medicine_id=medicine.id,
                medicine_name=medicine.name,
                quantity=item.quantity,
                price=medicine.price
            ))
    
    return ListDetailResponse(
        id=lst.id,
        name=lst.name,
        created_at=lst.created_at,
        items=items
    )

@router.post("/{list_id}/items")
async def add_item_to_list(
    list_id: int,
    item_data: ListItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Добавление товара в список"""
    # Проверяем что список принадлежит пользователю
    lst = db.query(MedicineList).filter(
        MedicineList.id == list_id,
        MedicineList.user_id == current_user.id
    ).first()
    
    if not lst:
        raise HTTPException(status_code=404, detail="List not found")
    
    # Проверяем существование лекарства
    medicine = db.query(Medicine).filter(Medicine.id == item_data.medicine_id).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")
    
    # Проверяем, есть ли уже это лекарство в списке
    existing_item = db.query(ListItem).filter(
        ListItem.list_id == list_id,
        ListItem.medicine_id == item_data.medicine_id
    ).first()
    
    if existing_item:
        existing_item.quantity += item_data.quantity
    else:
        list_item = ListItem(
            list_id=list_id,
            medicine_id=item_data.medicine_id,
            quantity=item_data.quantity
        )
        db.add(list_item)
    
    db.commit()
    return {"success": True}

@router.delete("/{list_id}/items/{item_id}")
async def remove_item_from_list(
    list_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удаление товара из списка"""
    # Проверяем что список принадлежит пользователю
    lst = db.query(MedicineList).filter(
        MedicineList.id == list_id,
        MedicineList.user_id == current_user.id
    ).first()
    
    if not lst:
        raise HTTPException(status_code=404, detail="List not found")
    
    # Удаляем товар
    item = db.query(ListItem).filter(
        ListItem.id == item_id,
        ListItem.list_id == list_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(item)
    db.commit()
    return {"success": True}

@router.delete("/{list_id}")
async def delete_list(
    list_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удаление списка"""
    lst = db.query(MedicineList).filter(
        MedicineList.id == list_id,
        MedicineList.user_id == current_user.id
    ).first()
    
    if not lst:
        raise HTTPException(status_code=404, detail="List not found")
    
    db.delete(lst)
    db.commit()
    return {"success": True}