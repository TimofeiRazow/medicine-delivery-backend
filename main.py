from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, users, addresses, medicine, cart, orders, courier, lists, admin, operator, websocket
from app.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="API для сервиса доставки лекарств",
    version="1.0.0"
)

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роуты
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(addresses.router)
app.include_router(medicine.router)
app.include_router(medicine.categories_router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(courier.router)
app.include_router(lists.router)
app.include_router(admin.router)
app.include_router(operator.router)
app.include_router(websocket.router)

@app.get("/")
async def root():
    return {
        "message": "Medicine Delivery API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)