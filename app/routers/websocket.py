from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.websocket_manager import manager
from app.models import Order, User
from app.auth import verify_token
import json

router = APIRouter(tags=["WebSocket"])

@router.websocket("/ws/orders/{order_id}")
async def websocket_order_updates(
    websocket: WebSocket,
    order_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    WebSocket для получения обновлений конкретного заказа
    Использование: ws://localhost:8000/ws/orders/123?token=YOUR_JWT_TOKEN
    """
    # Проверяем токен
    user_id = verify_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return
    
    # Проверяем что заказ существует и принадлежит пользователю или курьеру
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        await websocket.close(code=1008, reason="Order not found")
        return
    
    if order.user_id != user_id and order.courier_id != user_id:
        await websocket.close(code=1008, reason="Not authorized")
        return
    
    # Подключаем
    await manager.connect_to_order(websocket, order_id)
    
    try:
        # Отправляем приветственное сообщение
        await websocket.send_json({
            "type": "connected",
            "order_id": order_id,
            "message": "Connected to order updates"
        })
        
        # Слушаем входящие сообщения (для keep-alive)
        while True:
            data = await websocket.receive_text()
            # Можно обрабатывать команды от клиента
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@router.websocket("/ws/courier/orders")
async def websocket_courier_orders(
    websocket: WebSocket,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    WebSocket для курьеров для получения уведомлений о новых заказах
    Использование: ws://localhost:8000/ws/courier/orders?token=YOUR_JWT_TOKEN
    """
    # Проверяем токен
    user_id = verify_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return
    
    # Проверяем что пользователь - курьер
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.role.value != "courier":
        await websocket.close(code=1008, reason="Not a courier")
        return
    
    # Подключаем
    await manager.connect_courier(websocket)
    
    try:
        # Отправляем приветственное сообщение
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to courier updates"
        })
        
        # Слушаем входящие сообщения
        while True:
            data = await websocket.receive_text()
            
            # Обработка сообщений от курьера
            try:
                message = json.loads(data)
                
                # Обновление геолокации
                if message.get("type") == "location_update":
                    order_id = message.get("order_id")
                    latitude = message.get("latitude")
                    longitude = message.get("longitude")
                    
                    if order_id and latitude and longitude:
                        # Проверяем что заказ принадлежит курьеру
                        order = db.query(Order).filter(
                            Order.id == order_id,
                            Order.courier_id == user_id
                        ).first()
                        
                        if order:
                            await manager.broadcast_courier_location(
                                order_id,
                                order.user_id,
                                latitude,
                                longitude
                            )
            except json.JSONDecodeError:
                pass
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@router.websocket("/ws/user/orders")
async def websocket_user_orders(
    websocket: WebSocket,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    WebSocket для пользователей для получения обновлений всех их заказов
    Использование: ws://localhost:8000/ws/user/orders?token=YOUR_JWT_TOKEN
    """
    # Проверяем токен
    user_id = verify_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return
    
    # Подключаем
    await manager.connect_user(websocket, user_id)
    
    try:
        # Отправляем приветственное сообщение
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to user orders updates"
        })
        
        # Слушаем входящие сообщения (для keep-alive)
        while True:
            data = await websocket.receive_text()
            # Можно обрабатывать команды от клиента
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)