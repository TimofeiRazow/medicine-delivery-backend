from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import json

class ConnectionManager:
    """Управление WebSocket соединениями"""
    
    def __init__(self):
        # Соединения по ID заказа
        self.order_connections: Dict[int, List[WebSocket]] = {}
        # Соединения курьеров
        self.courier_connections: List[WebSocket] = []
        # Соединения пользователей по user_id
        self.user_connections: Dict[int, List[WebSocket]] = {}
    
    async def connect_to_order(self, websocket: WebSocket, order_id: int):
        """Подключение к обновлениям конкретного заказа"""
        await websocket.accept()
        if order_id not in self.order_connections:
            self.order_connections[order_id] = []
        self.order_connections[order_id].append(websocket)
    
    async def connect_courier(self, websocket: WebSocket):
        """Подключение курьера для получения новых заказов"""
        await websocket.accept()
        self.courier_connections.append(websocket)
    
    async def connect_user(self, websocket: WebSocket, user_id: int):
        """Подключение пользователя для получения обновлений его заказов"""
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Отключение WebSocket"""
        # Удаляем из заказов
        for order_id in list(self.order_connections.keys()):
            if websocket in self.order_connections[order_id]:
                self.order_connections[order_id].remove(websocket)
                if not self.order_connections[order_id]:
                    del self.order_connections[order_id]
        
        # Удаляем из курьеров
        if websocket in self.courier_connections:
            self.courier_connections.remove(websocket)
        
        # Удаляем из пользователей
        for user_id in list(self.user_connections.keys()):
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
                if not self.user_connections[user_id]:
                    del self.user_connections[user_id]
    
    async def send_to_order(self, order_id: int, message: dict):
        """Отправить сообщение всем подключенным к заказу"""
        if order_id in self.order_connections:
            disconnected = []
            for connection in self.order_connections[order_id]:
                try:
                    await connection.send_json(message)
                except:
                    disconnected.append(connection)
            
            # Удаляем отключенные соединения
            for conn in disconnected:
                self.order_connections[order_id].remove(conn)
    
    async def send_to_couriers(self, message: dict):
        """Отправить сообщение всем курьерам"""
        disconnected = []
        for connection in self.courier_connections:
            try:
                await connection.send_json(message)
            except:
                disconnected.append(connection)
        
        # Удаляем отключенные соединения
        for conn in disconnected:
            self.courier_connections.remove(conn)
    
    async def send_to_user(self, user_id: int, message: dict):
        """Отправить сообщение конкретному пользователю"""
        if user_id in self.user_connections:
            disconnected = []
            for connection in self.user_connections[user_id]:
                try:
                    await connection.send_json(message)
                except:
                    disconnected.append(connection)
            
            # Удаляем отключенные соединения
            for conn in disconnected:
                self.user_connections[user_id].remove(conn)
    
    async def broadcast_order_status(self, order_id: int, user_id: int, status: str, data: dict = None):
        """Отправить обновление статуса заказа всем заинтересованным"""
        message = {
            "type": "order_status_updated",
            "order_id": order_id,
            "status": status,
            "timestamp": data.get("timestamp") if data else None,
            "data": data or {}
        }
        
        # Отправляем заказу
        await self.send_to_order(order_id, message)
        
        # Отправляем пользователю
        await self.send_to_user(user_id, message)
    
    async def broadcast_new_order(self, order_data: dict):
        """Уведомить всех курьеров о новом заказе"""
        message = {
            "type": "new_order",
            "order": order_data
        }
        await self.send_to_couriers(message)
    
    async def broadcast_courier_location(self, order_id: int, user_id: int, latitude: float, longitude: float):
        """Отправить обновление геолокации курьера"""
        message = {
            "type": "courier_location_updated",
            "order_id": order_id,
            "latitude": latitude,
            "longitude": longitude
        }
        
        await self.send_to_order(order_id, message)
        await self.send_to_user(user_id, message)

# Глобальный экземпляр менеджера
manager = ConnectionManager()