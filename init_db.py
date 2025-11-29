from sqlalchemy import create_engine
from app.models import Base
from app.config import settings

def init_db():
    """Создание всех таблиц в базе данных"""
    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    init_db()