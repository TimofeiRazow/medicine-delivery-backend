from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Category, Medicine
from app.config import settings
from decimal import Decimal

def init_db():
    """Создание всех таблиц в базе данных"""
    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

def seed_data():
    """Добавление категорий и товаров"""
    engine = create_engine(settings.DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Категории
    category_names = [
        "Анальгетики",
        "Антибиотики",
        "Антациды",
        "Антидепрессанты",
        "Слабительные",
        "Гормональные",
        "Витамины и минералы",
        "Противовирусные",
        "Противовоспалительные",
        "Обезболивающие",
        "НПВС",
        "ЖКТ",
        "Другое"
    ]

    categories = {}
    for name in category_names:
        cat = Category(name=name)
        session.add(cat)
        categories[name] = cat  # чтобы потом использовать для привязки к medicine

    session.commit()
    print("Categories added successfully!")

    # Товары (место под image_url оставлено пустым)
    medicines = [
        {"name": "Аспирин", "category": "НПВС", "price": Decimal("100.00"), "image_url": "https://apteka-talap.kz/upload/iblock/973/rmhdqlq70job791me3oieybnen5u3b0j.jpeg"},
        {"name": "Парацетамол", "category": "Анальгетики", "price": Decimal("80.00"), "image_url": "https://cvetnaya.kz/images/detailed/34/13354021.png"},
        {"name": "Цитрамон", "category": "Анальгетики", "price": Decimal("50.00"), "image_url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR4kl2GRpk1EzKMEt1Itpggn_l0Cp9VTsNe7g&s"},
        {"name": "Вата", "category": "Другое", "price": Decimal("20.00"), "image_url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQZ_eHHxVzY_NHFu4ZqXxdQ2sHNM0JaMRQykg&s"},
        {"name": "Этиловый спирт", "category": "Другое", "price": Decimal("150.00"), "image_url": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSnaRztum3wtoUvjY6HqibwKrWtFP4Dra7a5g&s"},
        {"name": "Диклофенак тева 75мг", "category": "НПВС", "price": Decimal("120.00"), "image_url": "https://st.europharma.kz/cache/product/311/x800_686e501b4db87.jpg"},
        {"name": "Витамин D3 600IU", "category": "Витамины и минералы", "price": Decimal("200.00"), "image_url": "https://kz.club120.com/upload/resize_cache/iblock/515/400_400_140cd750bba9870f18aada2478b24840a/515e35a84a49aeb17717ee444f19b3ca.jpg"}
    ]

    for med in medicines:
        medicine = Medicine(
            name=med["name"],
            category=categories[med["category"]],
            price=med["price"],
            image_url=med["image_url"]
        )
        session.add(medicine)

    session.commit()
    print("Medicines added successfully!")

if __name__ == "__main__":
    init_db()
    seed_data()
