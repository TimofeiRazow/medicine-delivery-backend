from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal
from app.database import get_db
from app.schemas import (
    ParseMedicinesRequest, ParseMedicinesResponse, SuggestedMedicine,
    OperatorOrderCreate, OperatorOrderResponse, MedicineResponse
)
from app.models import User, Medicine, Order, OrderItem, Address, OrderStatus, PaymentMethod, UserRole
import re

router = APIRouter(prefix="/api/operator", tags=["Operator"])

def parse_medicine_text(text: str, db: Session) -> List[SuggestedMedicine]:
    """
    Простой AI-подобный парсинг текста для извлечения лекарств
    В продакшене здесь был бы вызов OpenAI/Claude API
    """
    results = []
    
    # Нормализация текста
    text = text.lower().strip()
    
    # Получаем все лекарства из БД
    all_medicines = db.query(Medicine).all()
    
    # Ключевые слова для определения количества
    quantity_patterns = [
        (r'(\d+)\s*штук[иа]?', lambda m: int(m.group(1))),
        (r'(\d+)\s*упаковк[иа]?', lambda m: int(m.group(1))),
        (r'(\d+)\s*пачк[иа]?', lambda m: int(m.group(1))),
        (r'(\d+)\s*шт', lambda m: int(m.group(1))),
    ]
    
    # Разбиваем текст на предложения/фразы
    phrases = re.split(r'[,;.]|\s+и\s+|\s+ещё\s+|\s+также\s+', text)
    
    for phrase in phrases:
        phrase = phrase.strip()
        if len(phrase) < 3:
            continue
        
        # Ищем совпадения с названиями лекарств
        best_match = None
        best_confidence = 0.0
        
        for medicine in all_medicines:
            medicine_name = medicine.name.lower()
            
            # Точное совпадение
            if medicine_name in phrase:
                confidence = 0.95
                if confidence > best_confidence:
                    best_match = medicine
                    best_confidence = confidence
            
            # Частичное совпадение
            elif any(word in phrase for word in medicine_name.split() if len(word) > 3):
                confidence = 0.70
                if confidence > best_confidence:
                    best_match = medicine
                    best_confidence = confidence
            
            # Похожее слово (простая проверка)
            elif len(medicine_name) > 4 and medicine_name[:4] in phrase:
                confidence = 0.50
                if confidence > best_confidence:
                    best_match = medicine
                    best_confidence = confidence
        
        # Определяем количество
        quantity = 1
        for pattern, extractor in quantity_patterns:
            match = re.search(pattern, phrase)
            if match:
                quantity = extractor(match)
                break
        
        # Определяем дозировку и форму (упрощенно)
        dosage = None
        form = None
        
        # Ищем дозировку (например: 500мг, 10ml)
        dosage_match = re.search(r'(\d+)\s*(мг|г|мл|ml|mg)', phrase)
        if dosage_match:
            dosage = dosage_match.group(0)
        
        # Ищем форму выпуска
        forms = ['таблетк', 'капл', 'мазь', 'сироп', 'порошок', 'раствор', 'капсул']
        for f in forms:
            if f in phrase:
                form = f + 'и' if f.endswith('к') else f
                break
        
        if best_match and best_confidence > 0.4:
            results.append(SuggestedMedicine(
                medicine_id=best_match.id,
                suggested_name=best_match.name,
                dosage=dosage,
                form=form,
                price=best_match.price,
                confidence=best_confidence
            ))
    
    # Удаляем дубликаты
    unique_results = []
    seen_ids = set()
    for result in results:
        if result.medicine_id not in seen_ids:
            unique_results.append(result)
            seen_ids.add(result.medicine_id)
    
    return unique_results

@router.post("/parse-medicines", response_model=ParseMedicinesResponse)
async def parse_medicines(
    request: ParseMedicinesRequest,
    db: Session = Depends(get_db)
):
    """
    Парсинг текста для извлечения лекарств
    Использует простой алгоритм поиска по названиям
    """
    medicines = parse_medicine_text(request.text, db)
    
    return ParseMedicinesResponse(medicines=medicines)

@router.get("/search-medicine", response_model=List[MedicineResponse])
async def search_medicine(
    q: str,
    db: Session = Depends(get_db)
):
    """Поиск лекарств для оператора"""
    medicines = db.query(Medicine).filter(
        Medicine.name.ilike(f"%{q}%")
    ).limit(10).all()
    
    return medicines

@router.get("/customer-addresses/{phone}")
async def get_customer_addresses(
    phone: str,
    db: Session = Depends(get_db)
):
    """
    Получение всех адресов клиента по номеру телефона
    Для использования call-оператором
    """
    # Ищем пользователя по телефону
    user = db.query(User).filter(User.phone == phone).first()
    
    if not user:
        # Если пользователь не найден, возвращаем пустой список
        return {
            "user_exists": False,
            "addresses": []
        }
    
    # Получаем все адреса пользователя
    addresses = db.query(Address).filter(Address.user_id == user.id).all()
    
    return {
        "user_exists": True,
        "user_id": user.id,
        "user_name": user.name,
        "addresses": [
            {
                "id": addr.id,
                "label": addr.label,
                "address_text": addr.address_text,
                "latitude": addr.latitude,
                "longitude": addr.longitude
            }
            for addr in addresses
        ]
    }

@router.post("/customer-address")
async def create_customer_address(
    phone: str,
    address_data: dict,
    db: Session = Depends(get_db)
):
    """
    Создание нового адреса для клиента
    Используется когда оператор добавляет новый адрес во время звонка
    """
    # Ищем или создаем пользователя
    user = db.query(User).filter(User.phone == phone).first()
    
    if not user:
        # Создаем нового пользователя
        user = User(
            phone=phone,
            role=UserRole.USER,
            name=f"Клиент {phone[-4:]}"
        )
        db.add(user)
        db.flush()
    
    # Создаем адрес
    new_address = Address(
        user_id=user.id,
        label=address_data.get("label", "Адрес"),
        address_text=address_data.get("address_text", ""),
        latitude=float(address_data.get("latitude", 0.0)),
        longitude=float(address_data.get("longitude", 0.0))
    )
    
    db.add(new_address)
    db.commit()
    db.refresh(new_address)
    
    return {
        "success": True,
        "address_id": new_address.id,
        "address": {
            "id": new_address.id,
            "label": new_address.label,
            "address_text": new_address.address_text,
            "latitude": new_address.latitude,
            "longitude": new_address.longitude
        }
    }

@router.post("/create-order", response_model=OperatorOrderResponse)
async def create_order_for_customer(
    order_data: OperatorOrderCreate,
    db: Session = Depends(get_db)
):
    """
    Создание заказа оператором от имени клиента
    """
    # Поиск или создание пользователя
    user = db.query(User).filter(User.phone == order_data.phone).first()
    if not user:
        user = User(
            phone=order_data.phone,
            role=UserRole.USER,
            name=f"Клиент {order_data.phone[-4:]}"
        )
        db.add(user)
        db.flush()
    
    # Создаём адрес если не указан
    address_id = order_data.address_id
    if not address_id:
        # Создаём адрес по умолчанию (оператор должен уточнить)
        address = Address(
            user_id=user.id,
            label="Адрес по телефону",
            address_text="Требуется уточнение",
            latitude=0.0,
            longitude=0.0
        )
        db.add(address)
        db.flush()
        address_id = address.id
    
    # Проверяем что адрес принадлежит пользователю
    address = db.query(Address).filter(
        Address.id == address_id,
        Address.user_id == user.id
    ).first()
    
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    
    # Рассчитываем общую стоимость
    total_price = Decimal(0)
    order_items_data = []
    
    for item in order_data.medicines:
        medicine = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if not medicine:
            raise HTTPException(
                status_code=404,
                detail=f"Medicine {item.medicine_id} not found"
            )
        
        item_total = medicine.price * item.quantity
        total_price += item_total
        order_items_data.append({
            "medicine_id": medicine.id,
            "quantity": item.quantity,
            "price_at_time": medicine.price
        })
    
    # Создаём заказ
    order = Order(
        user_id=user.id,
        address_id=address_id,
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
    
    db.commit()
    db.refresh(order)
    
    return OperatorOrderResponse(
        order_id=order.id,
        success=True
    )