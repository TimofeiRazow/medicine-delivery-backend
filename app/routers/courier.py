from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime
from app.database import get_db
from app.schemas import (
    AvailableOrderResponse, CourierOrderResponse, OrderStatusUpdate,
    CourierBalanceResponse, CourierTransactionResponse, WithdrawRequest
)
from app.auth import get_current_courier
from app.models import (
    User, Order, OrderStatus, CourierBalance, 
    CourierTransaction, TransactionType, OrderItem, Medicine
)
from app.websocket_manager import manager

router = APIRouter(prefix="/api/courier", tags=["Courier"])

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Расчет расстояния между двумя точками в километрах"""
    R = 6371  # Радиус Земли в км
    
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    
    a = sin(delta_lat/2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    
    return R * c

@router.get("/orders/available", response_model=List[AvailableOrderResponse])
async def get_available_orders(
    latitude: float = Query(...),
    longitude: float = Query(...),
    limit: int = Query(10, ge=1, le=50),
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Получение доступных заказов для курьера"""
    # Проверяем баланс курьера
    balance = db.query(CourierBalance).filter(
        CourierBalance.courier_id == current_courier.id
    ).first()
    
    if balance and balance.balance < 0:
        raise HTTPException(
            status_code=403,
            detail="Negative balance. Cannot take new orders."
        )
    
    # Получаем заказы со статусом CREATED
    orders = db.query(Order).filter(
        Order.status == OrderStatus.CREATED
    ).limit(limit * 3).all()  # Берём больше для сортировки по расстоянию
    
    response = []
    for order in orders:
        distance = calculate_distance(
            latitude, longitude,
            order.address.latitude, order.address.longitude
        )
        
        response.append(AvailableOrderResponse(
            id=order.id,
            address_text=order.address.address_text,
            latitude=order.address.latitude,
            longitude=order.address.longitude,
            payment_method=order.payment_method.value,
            total_price=order.total_price,
            created_at=order.created_at,
            distance=round(distance, 2)
        ))
    
    # Сортируем по расстоянию и возвращаем только limit
    response.sort(key=lambda x: x.distance)
    return response[:limit]

@router.post("/orders/{order_id}/accept")
async def accept_order(
    order_id: int,
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Принятие заказа курьером"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.status == OrderStatus.CREATED
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found or already taken")
    
    order.courier_id = current_courier.id
    order.status = OrderStatus.ACCEPTED
    db.commit()
    
    return {
        "success": True,
        "order": {
            "id": order.id,
            "status": order.status.value
        }
    }

@router.get("/orders/my", response_model=List[CourierOrderResponse])
async def get_courier_orders(
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Получение заказов курьера"""
    orders = db.query(Order).filter(
        Order.courier_id == current_courier.id
    ).order_by(Order.created_at.desc()).all()
    
    response = []
    for order in orders:
        response.append(CourierOrderResponse(
            id=order.id,
            status=order.status.value,
            address_text=order.address.address_text,
            latitude=order.address.latitude,
            longitude=order.address.longitude,
            payment_method=order.payment_method.value,
            total_price=order.total_price,
            created_at=order.created_at
        ))
    
    return response

@router.patch("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Обновление статуса заказа"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.courier_id == current_courier.id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    new_status = OrderStatus(status_update.status)
    order.status = new_status
    
    # Если заказ завершён, начисляем деньги курьеру
    if new_status == OrderStatus.COMPLETED:
        # Создаём или обновляем баланс
        balance = db.query(CourierBalance).filter(
            CourierBalance.courier_id == current_courier.id
        ).first()
        
        if not balance:
            balance = CourierBalance(
                courier_id=current_courier.id,
                balance=Decimal(0)
            )
            db.add(balance)
            db.flush()
        
        # Рассчитываем комиссию (например, 20% от суммы заказа)
        commission = order.total_price * Decimal("0.20")
        balance.balance += commission
        
        # Создаём транзакцию
        transaction = CourierTransaction(
            courier_id=current_courier.id,
            order_id=order.id,
            amount=commission,
            type=TransactionType.ORDER_PAYMENT
        )
        db.add(transaction)
    
    db.commit()
    
    # WebSocket уведомление об изменении статуса
    await manager.broadcast_order_status(
        order_id=order.id,
        user_id=order.user_id,
        status=new_status.value,
        data={
            "timestamp": datetime.utcnow().isoformat(),
            "courier_name": current_courier.name or "Courier"
        }
    )
    
    return {"success": True}

@router.get("/orders/{order_id}")
async def get_order_detail(
    order_id: int,
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Получение детальной информации о заказе"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.courier_id == current_courier.id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Получаем товары
    items = []
    order_items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    for item in order_items:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        items.append({
            "medicine_name": medicine.name if medicine else "Unknown",
            "quantity": item.quantity,
            "price_at_time": float(item.price_at_time)
        })
    
    return {
        "id": order.id,
        "status": order.status.value,
        "address_text": order.address.address_text,
        "latitude": order.address.latitude,
        "longitude": order.address.longitude,
        "payment_method": order.payment_method.value,
        "total_price": float(order.total_price),
        "user": {
            "name": order.user.name or "User",
            "phone": order.user.phone
        },
        "items": items
    }

@router.get("/balance", response_model=CourierBalanceResponse)
async def get_balance(
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Получение баланса курьера"""
    balance = db.query(CourierBalance).filter(
        CourierBalance.courier_id == current_courier.id
    ).first()
    
    if not balance:
        # Создаём баланс если его нет
        balance = CourierBalance(
            courier_id=current_courier.id,
            balance=Decimal(0)
        )
        db.add(balance)
        db.commit()
        db.refresh(balance)
    
    return balance

@router.get("/transactions", response_model=List[CourierTransactionResponse])
async def get_transactions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Получение истории транзакций"""
    transactions = db.query(CourierTransaction).filter(
        CourierTransaction.courier_id == current_courier.id
    ).order_by(CourierTransaction.created_at.desc()).offset(offset).limit(limit).all()
    
    return transactions

@router.post("/withdraw")
async def withdraw_balance(
    withdraw_data: WithdrawRequest,
    current_courier: User = Depends(get_current_courier),
    db: Session = Depends(get_db)
):
    """Вывод средств"""
    balance = db.query(CourierBalance).filter(
        CourierBalance.courier_id == current_courier.id
    ).first()
    
    if not balance or balance.balance < withdraw_data.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    balance.balance -= withdraw_data.amount
    
    # Создаём транзакцию
    transaction = CourierTransaction(
        courier_id=current_courier.id,
        amount=-withdraw_data.amount,
        type=TransactionType.WITHDRAWAL
    )
    db.add(transaction)
    
    db.commit()
    db.refresh(balance)
    
    return {
        "success": True,
        "new_balance": float(balance.balance)
    }