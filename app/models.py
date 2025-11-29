from sqlalchemy import Column, Integer, String, Float, Integer, Numeric, Text, Enum, ForeignKey, TIMESTAMP, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()

class UserRole(str, enum.Enum):
    USER = "user"
    COURIER = "courier"

class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    CARD_ON_DELIVERY = "card_on_delivery"
    ONLINE = "online"

class OrderStatus(str, enum.Enum):
    CREATED = "created"
    ACCEPTED = "accepted"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class TransactionType(str, enum.Enum):
    ORDER_PAYMENT = "order_payment"
    WITHDRAWAL = "withdrawal"
    CORRECTION = "correction"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.USER)
    name = Column(String(255))
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")
    lists = relationship("List", back_populates="user", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", foreign_keys="Order.user_id", back_populates="user")
    courier_orders = relationship("Order", foreign_keys="Order.courier_id", back_populates="courier")


class Address(Base):
    __tablename__ = "addresses"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(100))
    address_text = Column(String(500), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    
    user = relationship("User", back_populates="addresses")
    orders = relationship("Order", back_populates="address")


class Category(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    
    medicines = relationship("Medicine", back_populates="category")


class Medicine(Base):
    __tablename__ = "medicine"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    category_id = Column(Integer, ForeignKey("categories.id"))
    price = Column(Numeric(10, 2), nullable=False)
    image_url = Column(Text)
    
    category = relationship("Category", back_populates="medicines")
    list_items = relationship("ListItem", back_populates="medicine")
    cart_items = relationship("CartItem", back_populates="medicine")
    order_items = relationship("OrderItem", back_populates="medicine")


class List(Base):
    __tablename__ = "lists"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    user = relationship("User", back_populates="lists")
    items = relationship("ListItem", back_populates="list", cascade="all, delete-orphan")


class ListItem(Base):
    __tablename__ = "list_items"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    list_id = Column(Integer, ForeignKey("lists.id", ondelete="CASCADE"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicine.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    
    list = relationship("List", back_populates="items")
    medicine = relationship("Medicine", back_populates="list_items")


class CartItem(Base):
    __tablename__ = "cart_items"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicine.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    
    user = relationship("User", back_populates="cart_items")
    medicine = relationship("Medicine", back_populates="cart_items")


class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    address_id = Column(Integer, ForeignKey("addresses.id"), nullable=False)
    courier_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    payment_method = Column(Enum(PaymentMethod), nullable=False)
    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.CREATED)
    total_price = Column(Numeric(10, 2), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    user = relationship("User", foreign_keys=[user_id], back_populates="orders")
    courier = relationship("User", foreign_keys=[courier_id], back_populates="courier_orders")
    address = relationship("Address", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicine.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price_at_time = Column(Numeric(10, 2), nullable=False)
    
    order = relationship("Order", back_populates="items")
    medicine = relationship("Medicine", back_populates="order_items")


class CourierBalance(Base):
    __tablename__ = "courier_balance"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    courier_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    balance = Column(Numeric(10, 2), nullable=False, default=0)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    courier = relationship("User")
    transactions = relationship("CourierTransaction", back_populates="courier_balance")


class CourierTransaction(Base):
    __tablename__ = "courier_transactions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    balance_id = Column(Integer, ForeignKey("courier_balance.id"), nullable=False)  # <- добавлено
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    amount = Column(Numeric(10, 2), nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    courier_balance = relationship("CourierBalance", back_populates="transactions")
    order = relationship("Order")
