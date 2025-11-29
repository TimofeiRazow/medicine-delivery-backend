from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import User, Category, Medicine, UserRole
from app.config import settings
from decimal import Decimal

def seed_database():
    """Добавление тестовых данных в БД"""
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже данные
        if db.query(Category).count() > 0:
            print("Database already has data. Skipping seed.")
            return
        
        # Добавляем категории
        categories = [
            Category(name="Противовирусные"),
            Category(name="Витамины"),
            Category(name="Обезболивающие"),
            Category(name="От давления"),
            Category(name="Антибиотики"),
            Category(name="Желудочно-кишечные"),
        ]
        db.add_all(categories)
        db.commit()
        print("✓ Categories added")
        
        # Добавляем лекарства
        medicines = [
            # Противовирусные
            Medicine(
                name="Арбидол",
                description="Противовирусный препарат для лечения гриппа и ОРВИ",
                category_id=1,
                price=Decimal("850.00"),
                image_url="https://example.com/arbidol.jpg"
            ),
            Medicine(
                name="Кагоцел",
                description="Противовирусное средство",
                category_id=1,
                price=Decimal("520.00"),
                image_url="https://example.com/kagocell.jpg"
            ),
            
            # Витамины
            Medicine(
                name="Витамин C",
                description="Аскорбиновая кислота 500мг",
                category_id=2,
                price=Decimal("320.00"),
                image_url="https://example.com/vitamin-c.jpg"
            ),
            Medicine(
                name="Мультивитамины",
                description="Комплекс витаминов и минералов",
                category_id=2,
                price=Decimal("1200.00"),
                image_url="https://example.com/multivitamin.jpg"
            ),
            
            # Обезболивающие
            Medicine(
                name="Анальгин",
                description="Обезболивающее средство",
                category_id=3,
                price=Decimal("45.00"),
                image_url="https://example.com/analgin.jpg"
            ),
            Medicine(
                name="Парацетамол",
                description="Жаропонижающее и обезболивающее",
                category_id=3,
                price=Decimal("65.00"),
                image_url="https://example.com/paracetamol.jpg"
            ),
            
            # От давления
            Medicine(
                name="Эналаприл",
                description="Препарат для снижения артериального давления",
                category_id=4,
                price=Decimal("180.00"),
                image_url="https://example.com/enalapril.jpg"
            ),
            Medicine(
                name="Каптоприл",
                description="Гипотензивное средство",
                category_id=4,
                price=Decimal("95.00"),
                image_url="https://example.com/captopril.jpg"
            ),
            
            # Антибиотики
            Medicine(
                name="Амоксициллин",
                description="Антибиотик широкого спектра",
                category_id=5,
                price=Decimal("250.00"),
                image_url="https://example.com/amoxicillin.jpg"
            ),
            
            # Желудочно-кишечные
            Medicine(
                name="Омепразол",
                description="Препарат для лечения язвы желудка",
                category_id=6,
                price=Decimal("340.00"),
                image_url="https://example.com/omeprazole.jpg"
            ),
            Medicine(
                name="Активированный уголь",
                description="Энтеросорбент",
                category_id=6,
                price=Decimal("35.00"),
                image_url="https://example.com/activated-carbon.jpg"
            ),
        ]
        db.add_all(medicines)
        db.commit()
        print("✓ Medicines added")
        
        # Добавляем тестового пользователя
        test_user = User(
            phone="+77001234567",
            role=UserRole.USER,
            name="Тестовый пользователь"
        )
        db.add(test_user)
        
        # Добавляем тестового курьера
        test_courier = User(
            phone="+77007654321",
            role=UserRole.COURIER,
            name="Тестовый курьер"
        )
        db.add(test_courier)
        
        db.commit()
        print("✓ Test users added")
        
        print("\n✅ Database seeded successfully!")
        print("\nTest accounts:")
        print("User phone: +77001234567")
        print("Courier phone: +77007654321")
        print("\nIn DEBUG mode, SMS codes will be printed to console.")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()