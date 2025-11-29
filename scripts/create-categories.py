#!/usr/bin/env python3
"""
Скрипт для создания категорий лекарств через API
Использование: python seed_categories.py
"""

import requests
import json
from typing import List

API_URL = "http://localhost:8000/api/admin/categories"

# Список категорий
CATEGORIES: List[str] = [
    "Противовирусные и противопростудные",
    "Антибиотики",
    "Обезболивающие и жаропонижающие",
    "Витамины и минералы",
    "Желудочно-кишечные препараты",
    "Сердечно-сосудистые препараты",
    "От давления (гипотензивные)",
    "Противоаллергические",
    "Дерматологические (для кожи)",
    "Офтальмологические (для глаз)",
    "Отоларингологические (ухо, горло, нос)",
    "Неврологические и психотропные",
    "Эндокринологические (гормональные)",
    "Противовоспалительные",
    "Иммуномодуляторы",
    "Антисептики и дезинфицирующие",
    "Противогрибковые",
    "Противопаразитарные",
    "Урологические",
    "Гинекологические",
    "Препараты для дыхательной системы",
    "Противокашлевые и отхаркивающие",
    "БАДы и пищевые добавки",
    "Перевязочные материалы и медизделия",
    "Детские препараты",
    "Средства гигиены",
    "Диагностические средства (тесты)",
    "Препараты для суставов и костей",
    "Онкологические препараты",
    "Стоматологические препараты",
    "Препараты для печени",
    "Препараты для почек",
    "Противодиабетические",
    "Средства для похудения",
    "Препараты для улучшения памяти",
    "Седативные и снотворные",
    "Спазмолитики",
    "Ферментные препараты",
    "Препараты для вен (венотоники)",
    "Контрацептивы",
]


def create_category(name: str) -> bool:
    """Создание категории через API"""
    try:
        response = requests.post(
            API_URL,
            json={"name": name},
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        
        if response.status_code in [200, 201]:
            return True
        else:
            print(f"    ❌ Ошибка: {response.status_code} - {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"    ❌ Ошибка соединения: {e}")
        return False


def main():
    """Основная функция"""
    print("🚀 Начинаем добавление категорий лекарств...")
    print()
    
    success_count = 0
    error_count = 0
    
    for i, category in enumerate(CATEGORIES, 1):
        print(f"[{i}/{len(CATEGORIES)}] Добавление: {category} ... ", end="")
        
        if create_category(category):
            print("✅ Успешно")
            success_count += 1
        else:
            error_count += 1
    
    print()
    print("━" * 50)
    print("📊 Результаты:")
    print(f"   ✅ Успешно добавлено: {success_count}")
    print(f"   ❌ Ошибок: {error_count}")
    print("━" * 50)
    print()
    print("✨ Готово! Категории добавлены в базу данных.")
    
    # Показываем созданные категории
    if success_count > 0:
        print("\n📋 Проверяем созданные категории...")
        try:
            response = requests.get("http://localhost:8000/api/categories", timeout=5)
            if response.status_code == 200:
                categories = response.json()
                print(f"   Всего категорий в БД: {len(categories)}")
        except:
            pass


if __name__ == "__main__":
    main()