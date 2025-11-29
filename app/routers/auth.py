from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import PhoneRequest, VerifyCodeRequest, TokenResponse
from app.models import User, UserRole
from app.sms_service import send_sms_code, verify_sms_code
from app.auth import create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/send-code")
async def send_code(request: PhoneRequest):
    """Отправка SMS кода"""
    result = await send_sms_code(request.phone)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return result

# app/routers/auth.py
@router.post("/verify-code", response_model=TokenResponse)
async def verify_code(request: VerifyCodeRequest, db: Session = Depends(get_db)):
    """Проверка SMS кода и авторизация"""
    result = verify_sms_code(request.phone, request.code)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    # Поиск или создание пользователя
    user = db.query(User).filter(User.phone == request.phone).first()
    if not user:
        # Определяем роль из запроса
        user_role = UserRole.COURIER if request.role == "courier" else UserRole.USER
        user = User(phone=request.phone, role=user_role)
        db.add(user)
        db.commit()
        db.refresh(user)
    
    # Создание токена
    token = create_access_token({"user_id": user.id})
    
    return {
        "token": token,
        "user": {
            "id": user.id,
            "phone": user.phone,
            "role": user.role.value,
            "name": user.name
        }
    }