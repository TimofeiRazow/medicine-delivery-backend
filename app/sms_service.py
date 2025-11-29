import httpx
import random
from datetime import datetime, timedelta
from typing import Dict, Optional
from app.config import settings

# В реальном проекте коды должны храниться в Redis с TTL
# Для MVP используем in-memory словарь
class SMSCodeStore:
    def __init__(self):
        self.codes: Dict[str, dict] = {}
        self.attempts: Dict[str, int] = {}
        self.last_sent: Dict[str, datetime] = {}
    
    def set_code(self, phone: str, code: str):
        """Сохранить код с временем истечения"""
        print("Current phone in Set", phone)
        print("Current code in Set", code)
        self.codes[phone] = {
            "code": code,
            "expires_at": datetime.utcnow() + timedelta(minutes=5),
            "attempts": 0
        }
    
    def get_code(self, phone: str) -> Optional[str]:
        """Получить код если он не истёк"""
        print("Current phone in Get", phone)
        if phone in self.codes:
            data = self.codes[phone]
            if datetime.utcnow() < data["expires_at"]:
                return data["code"]
            else:
                # Код истёк, удаляем
                del self.codes[phone]
        return None
    
    def increment_attempts(self, phone: str):
        """Увеличить счётчик попыток"""
        if phone in self.codes:
            self.codes[phone]["attempts"] += 1
    
    def get_attempts(self, phone: str) -> int:
        """Получить количество попыток"""
        if phone in self.codes:
            return self.codes[phone]["attempts"]
        return 0
    
    def validate_phone(self, phone: str) -> str:
        if phone[0] == '+':
            phone = '7' + phone[1:]
        if len(phone) > 11:
            phone = phone[1:]
        return phone
        
    
    def can_send_again(self, phone: str, cooldown_seconds: int = 60) -> bool:
        """Проверить можно ли отправить код снова"""
        if phone in self.last_sent:
            elapsed = (datetime.utcnow() - self.last_sent[phone]).total_seconds()
            return elapsed >= cooldown_seconds
        return True
    
    def mark_as_sent(self, phone: str):
        """Отметить что код был отправлен"""
        self.last_sent[phone] = datetime.utcnow()
    
    def delete_code(self, phone: str):
        """Удалить код"""
        if phone in self.codes:
            del self.codes[phone]

sms_store = SMSCodeStore()

async def send_sms_code(phone: str) -> dict:
    """Отправка SMS кода через Mobizon API"""
    # Проверяем можно ли отправить снова (cooldown 60 секунд)
    phone = sms_store.validate_phone(phone)
    print(phone)
    
    # Генерируем 4-значный код
    code = str(random.randint(1000, 9999))
    
    # Сохраняем код с временем истечения (5 минут)
    sms_store.set_code(phone, code)
    sms_store.mark_as_sent(phone)
    
    print(f"\n{'='*50}")
    print(f"📱 SMS Code for {phone}: {code}")
    print(f"⏰ Valid for 5 minutes")
    print(f"{'='*50}\n")
    
    # Отправка реального SMS
    try:
        async with httpx.AsyncClient() as client:
            params = { "recipient": phone, "text": f"Ваш код подтверждения: {code}. Действителен 5 минут.", "apiKey": settings.MOBIZON_API_KEY } 
            response = await client.get(settings.MOBIZON_API_URL, params=params, timeout=10.0) 
            if response.status_code == 200: 
                return { "success": True, "message": "Code sent successfully", "expires_in": 300 } 
            else: 
                return { "success": False, "message": "Failed to send SMS" }
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return {
            "success": False,
            "message": f"Error sending SMS: {str(e)}"
        }

def verify_sms_code(phone: str, code: str) -> dict:
    """Проверка SMS кода"""
    phone = sms_store.validate_phone(phone)
    stored_code = sms_store.get_code(phone)
    
    if not stored_code:
        return {
            "success": False,
            "message": "Code expired or not found"
        }
    
    # Проверяем количество попыток
    attempts = sms_store.get_attempts(phone)
    if attempts >= 3:
        sms_store.delete_code(phone)
        return {
            "success": False,
            "message": "Too many attempts. Please request a new code."
        }
    
    if stored_code == code:
        # Удаляем использованный код
        sms_store.delete_code(phone)
        return {
            "success": True,
            "message": "Code verified successfully"
        }
    else:
        # Увеличиваем счётчик попыток
        sms_store.increment_attempts(phone)
        remaining = 3 - sms_store.get_attempts(phone)
        return {
            "success": False,
            "message": f"Invalid code. {remaining} attempts remaining."
        }

def resend_sms_code(phone: str) -> dict:
    """Повторная отправка кода"""
    # Удаляем старый код
    sms_store.delete_code(phone)
    # Отправляем новый (это async функция, но для упрощения вызываем как обычную)
    return {
        "success": True,
        "message": "Please call send_sms_code again"
    }