from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

# Auth schemas
class PhoneRequest(BaseModel):
    phone: str = Field(..., pattern=r'^\+?[0-9]{10,15}$')

# app/schemas.py
class VerifyCodeRequest(BaseModel):
    phone: str
    code: str
    role: Optional[str] = "user"  # Новое поле

class TokenResponse(BaseModel):
    token: str
    user: dict

# User schemas
class UserBase(BaseModel):
    phone: str
    role: str
    name: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    phone: str
    role: str
    name: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    name: Optional[str] = None
    language: Optional[str] = None

# Address schemas
class AddressCreate(BaseModel):
    label: str
    address_text: str
    latitude: float
    longitude: float

class AddressResponse(BaseModel):
    id: int
    label: str
    address_text: str
    latitude: float
    longitude: float
    
    class Config:
        from_attributes = True

# Medicine schemas
class MedicineBase(BaseModel):
    name: str
    description: Optional[str] = None
    category_id: int
    price: Decimal
    image_url: Optional[str] = None

class MedicineCreate(MedicineBase):
    pass

class MedicineResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category_id: int
    price: Decimal
    image_url: Optional[str]
    
    class Config:
        from_attributes = True

class MedicineListResponse(BaseModel):
    items: List[MedicineResponse]
    total: int

# Category schemas
class CategoryResponse(BaseModel):
    id: int
    name: str
    
    class Config:
        from_attributes = True

class CategoryCreate(BaseModel):
    name: str

# List schemas
class ListCreate(BaseModel):
    name: str

class ListItemCreate(BaseModel):
    medicine_id: int
    quantity: int = 1

class ListItemResponse(BaseModel):
    id: int
    medicine_id: int
    medicine_name: str
    quantity: int
    price: Decimal

class ListResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    total_price: Decimal
    items_count: int
    
    class Config:
        from_attributes = True

class ListDetailResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    items: List[ListItemResponse]
    
    class Config:
        from_attributes = True

# Cart schemas
class CartItemCreate(BaseModel):
    medicine_id: int
    quantity: int = 1

class CartItemUpdate(BaseModel):
    quantity: int

class CartItemResponse(BaseModel):
    id: int
    medicine_id: int
    medicine_name: str
    price: Decimal
    image_url: Optional[str]
    quantity: int

class CartResponse(BaseModel):
    items: List[CartItemResponse]
    total_price: Decimal

# Order schemas
class OrderItemCreate(BaseModel):
    medicine_id: int
    quantity: int

class OrderCreate(BaseModel):
    address_id: int
    payment_method: str
    items: List[OrderItemCreate]

class OrderItemResponse(BaseModel):
    medicine_name: str
    quantity: int
    price_at_time: Decimal

class OrderResponse(BaseModel):
    id: int
    status: str
    total_price: Decimal
    created_at: datetime
    address: dict
    items_count: int
    
    class Config:
        from_attributes = True

class OrderDetailResponse(BaseModel):
    id: int
    status: str
    total_price: Decimal
    payment_method: str
    created_at: datetime
    address: dict
    courier: Optional[dict]
    items: List[OrderItemResponse]

class OrderCreateResponse(BaseModel):
    order_id: int
    total_price: Decimal
    status: str

# Courier schemas
class AvailableOrderResponse(BaseModel):
    id: int
    address_text: str
    latitude: float
    longitude: float
    payment_method: str
    total_price: Decimal
    created_at: datetime
    distance: Optional[float] = None

class CourierOrderResponse(BaseModel):
    id: int
    status: str
    address_text: str
    latitude: float
    longitude: float
    payment_method: str
    total_price: Decimal
    created_at: datetime

class OrderStatusUpdate(BaseModel):
    status: str

class CourierBalanceResponse(BaseModel):
    balance: Decimal
    updated_at: datetime

class CourierTransactionResponse(BaseModel):
    id: int
    amount: Decimal
    type: str
    order_id: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True

class WithdrawRequest(BaseModel):
    amount: Decimal

# Operator schemas
class ParseMedicinesRequest(BaseModel):
    text: str

class SuggestedMedicine(BaseModel):
    medicine_id: Optional[int]
    suggested_name: str
    dosage: Optional[str]
    form: Optional[str]
    price: Optional[Decimal]
    confidence: float
    quantity: int = 1  # Количество найденного лекарства

class ParseMedicinesResponse(BaseModel):
    medicines: List[SuggestedMedicine]

class OperatorOrderCreate(BaseModel):
    phone: str
    medicines: List[OrderItemCreate]
    address_id: Optional[int]
    payment_method: str

class OperatorOrderResponse(BaseModel):
    order_id: int
    success: bool