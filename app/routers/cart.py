from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal
from app.database import get_db
from app.schemas import CartItemCreate, CartItemUpdate, CartResponse, CartItemResponse
from app.auth import get_current_user
from app.models import User, CartItem, Medicine

router = APIRouter(prefix="/api/cart", tags=["Cart"])

@router.get("", response_model=CartResponse)
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение корзины пользователя"""
    cart_items = db.query(CartItem).filter(CartItem.user_id == current_user.id).all()
    
    items_response = []
    total_price = Decimal(0)
    
    for item in cart_items:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if medicine:
            items_response.append(CartItemResponse(
                id=item.id,
                medicine_id=medicine.id,
                medicine_name=medicine.name,
                price=medicine.price,
                image_url=medicine.image_url,
                quantity=item.quantity
            ))
            total_price += medicine.price * item.quantity
    
    return {
        "items": items_response,
        "total_price": total_price
    }

@router.post("")
async def add_to_cart(
    item_data: CartItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Добавление товара в корзину"""
    # Проверяем существование лекарства
    medicine = db.query(Medicine).filter(Medicine.id == item_data.medicine_id).first()
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")
    
    # Проверяем, есть ли уже этот товар в корзине
    existing_item = db.query(CartItem).filter(
        CartItem.user_id == current_user.id,
        CartItem.medicine_id == item_data.medicine_id
    ).first()
    
    if existing_item:
        existing_item.quantity += item_data.quantity
    else:
        cart_item = CartItem(
            user_id=current_user.id,
            medicine_id=item_data.medicine_id,
            quantity=item_data.quantity
        )
        db.add(cart_item)
    
    db.commit()
    return {"success": True}

@router.patch("/{item_id}")
async def update_cart_item(
    item_id: int,
    update_data: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Обновление количества товара в корзине"""
    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.user_id == current_user.id
    ).first()
    
    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    if update_data.quantity <= 0:
        db.delete(cart_item)
    else:
        cart_item.quantity = update_data.quantity
    
    db.commit()
    return {"success": True}

@router.delete("/{item_id}")
async def remove_from_cart(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удаление товара из корзины"""
    cart_item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.user_id == current_user.id
    ).first()
    
    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    db.delete(cart_item)
    db.commit()
    return {"success": True}

@router.delete("")
async def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Очистка корзины"""
    db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
    db.commit()
    return {"success": True}