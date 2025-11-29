from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import AddressCreate, AddressResponse
from app.auth import get_current_user
from app.models import User, Address

router = APIRouter(prefix="/api/addresses", tags=["Addresses"])

@router.get("", response_model=List[AddressResponse])
async def get_addresses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение всех адресов пользователя"""
    addresses = db.query(Address).filter(Address.user_id == current_user.id).all()
    return addresses

@router.post("", response_model=AddressResponse)
async def create_address(
    address_data: AddressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Создание нового адреса"""
    address = Address(
        user_id=current_user.id,
        **address_data.dict()
    )
    db.add(address)
    db.commit()
    db.refresh(address)
    return address

@router.delete("/{address_id}")
async def delete_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удаление адреса"""
    address = db.query(Address).filter(
        Address.id == address_id,
        Address.user_id == current_user.id
    ).first()
    
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    
    db.delete(address)
    db.commit()
    return {"success": True}