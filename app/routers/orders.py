from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
from app.database import get_db
from app.schemas import (
    OrderCreate, OrderCreateResponse, OrderResponse, 
    OrderDetailResponse, OrderItemResponse
)
from app.auth import get_current_user
from app.models import (
    User, Order, OrderItem, Medicine, Address, 
    CartItem, OrderStatus, PaymentMethod
)
from app.websocket_manager import manager

router = APIRouter(prefix="/api/orders", tags=["Orders"])

@router.post("", response_model=OrderCreateResponse)
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Создание нового заказа"""
    # Проверяем адрес
    address = db.query(Address).filter(
        Address.id == order_data.address_id,
        Address.user_id == current_user.id
    ).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    
    # Рассчитываем общую стоимость
    total_price = Decimal(0)
    order_items_data = []
    
    for item in order_data.items:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if not medicine:
            raise HTTPException(status_code=404, detail=f"Medicine {item.medicine_id} not found")
        
        item_total = medicine.price * item.quantity
        total_price += item_total
        order_items_data.append({
            "medicine_id": medicine.id,
            "quantity": item.quantity,
            "price_at_time": medicine.price
        })
    
    # Создаём заказ
    order = Order(
        user_id=current_user.id,
        address_id=order_data.address_id,
        payment_method=PaymentMethod(order_data.payment_method),
        status=OrderStatus.CREATED,
        total_price=total_price
    )
    db.add(order)
    db.flush()
    
    # Добавляем товары в заказ
    for item_data in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            **item_data
        )
        db.add(order_item)
    
    # Очищаем корзину (если товары были из корзины)
    db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
    
    db.commit()
    db.refresh(order)
    
    # WebSocket уведомление курьерам о новом заказе
    await manager.broadcast_new_order({
        "id": order.id,
        "address": address.address_text,
        "latitude": address.latitude,
        "longitude": address.longitude,
        "total_price": float(order.total_price),
        "payment_method": order.payment_method.value,
        "created_at": order.created_at.isoformat()
    })
    
    return {
        "order_id": order.id,
        "total_price": order.total_price,
        "status": order.status.value
    }

@router.get("", response_model=List[OrderResponse])
async def get_orders(
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение списка заказов пользователя"""
    orders = db.query(Order).filter(
        Order.user_id == current_user.id
    ).order_by(Order.created_at.desc()).offset(offset).limit(limit).all()
    
    response = []
    for order in orders:
        items_count = db.query(OrderItem).filter(OrderItem.order_id == order.id).count()
        response.append(OrderResponse(
            id=order.id,
            status=order.status.value,
            total_price=order.total_price,
            created_at=order.created_at,
            address={
                "label": order.address.label,
                "address_text": order.address.address_text
            },
            items_count=items_count
        ))
    
    return response

@router.get("/recent")
async def get_recent_orders(
    limit: int = Query(2, ge=1, le=10),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение последних заказов"""
    orders = db.query(Order).filter(
        Order.user_id == current_user.id
    ).order_by(Order.created_at.desc()).limit(limit).all()
    
    response = []
    for order in orders:
        items_count = db.query(OrderItem).filter(OrderItem.order_id == order.id).count()
        response.append({
            "id": order.id,
            "total_price": float(order.total_price),
            "created_at": order.created_at,
            "items_count": items_count
        })
    
    return response

@router.get("/{order_id}", response_model=OrderDetailResponse)
async def get_order_detail(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Получение детальной информации о заказе"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Получаем товары
    items = []
    order_items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    for item in order_items:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        items.append(OrderItemResponse(
            medicine_name=medicine.name if medicine else "Unknown",
            quantity=item.quantity,
            price_at_time=item.price_at_time
        ))
    
    # Информация о курьере
    courier_info = None
    if order.courier_id:
        courier = db.query(User).filter(User.id == order.courier_id).first()
        if courier:
            courier_info = {
                "name": courier.name or "Courier",
                "phone": courier.phone
            }
    
    return OrderDetailResponse(
        id=order.id,
        status=order.status.value,
        total_price=order.total_price,
        payment_method=order.payment_method.value,
        created_at=order.created_at,
        address={
            "label": order.address.label,
            "address_text": order.address.address_text,
            "latitude": order.address.latitude,
            "longitude": order.address.longitude
        },
        courier=courier_info,
        items=items
    )