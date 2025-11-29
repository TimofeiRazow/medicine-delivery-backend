# Medicine Delivery API - MVP

API для сервиса доставки лекарств пожилым людям.

## Технологии

- **FastAPI** - веб-фреймворк
- **SQLAlchemy** - ORM
- **PostgreSQL** - база данных
- **JWT** - аутентификация

## Установка и запуск

### 1. Установите зависимости

```bash
pip install -r requirements.txt
```

### 2. Настройте базу данных

Создайте PostgreSQL базу данных:

```sql
CREATE DATABASE medicine_delivery;
```

### 3. Настройте переменные окружения

Скопируйте `.env.example` в `.env` и настройте параметры:

```bash
cp .env.example .env
```

Отредактируйте `.env`:
- `DATABASE_URL` - строка подключения к PostgreSQL
- `SECRET_KEY` - секретный ключ для JWT (сгенерируйте новый!)
- `MOBIZON_API_KEY` - API ключ для отправки SMS

### 4. Инициализируйте базу данных

```bash
python init_db.py
```

### 5. Запустите сервер

```bash
python main.py
```

Или используйте uvicorn напрямую:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Откройте документацию API

После запуска откройте в браузере:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Структура проекта

```
.
├── app/
│   ├── routers/          # API endpoints
│   │   ├── auth.py       # Аутентификация
│   │   ├── users.py      # Пользователи
│   │   ├── addresses.py  # Адреса
│   │   ├── medicine.py   # Лекарства
│   │   ├── cart.py       # Корзина
│   │   ├── orders.py     # Заказы
│   │   └── courier.py    # Курьеры
│   ├── models.py         # SQLAlchemy модели
│   ├── schemas.py        # Pydantic схемы
│   ├── database.py       # Подключение к БД
│   ├── config.py         # Конфигурация
│   ├── auth.py           # JWT утилиты
│   └── sms_service.py    # SMS сервис
├── main.py               # Главный файл приложения
├── init_db.py           # Скрипт инициализации БД
├── requirements.txt      # Зависимости
└── .env.example         # Пример переменных окружения
```

## Основные эндпоинты

### Аутентификация
- `POST /api/auth/send-code` - Отправка SMS кода
- `POST /api/auth/verify-code` - Проверка кода и получение токена

### Пользователи
- `GET /api/users/me` - Текущий пользователь
- `PATCH /api/users/me` - Обновление профиля

### Адреса
- `GET /api/addresses` - Список адресов
- `POST /api/addresses` - Добавить адрес
- `DELETE /api/addresses/{id}` - Удалить адрес

### Лекарства
- `GET /api/medicine` - Поиск лекарств
- `GET /api/medicine/{id}` - Информация о лекарстве
- `GET /api/medicine/popular` - Популярные лекарства
- `GET /api/categories` - Список категорий

### Корзина
- `GET /api/cart` - Получить корзину
- `POST /api/cart` - Добавить в корзину
- `PATCH /api/cart/{item_id}` - Изменить количество
- `DELETE /api/cart/{item_id}` - Удалить из корзины

### Заказы
- `POST /api/orders` - Создать заказ
- `GET /api/orders` - Список заказов
- `GET /api/orders/{id}` - Детали заказа

### Курьеры
- `GET /api/courier/orders/available` - Доступные заказы
- `POST /api/courier/orders/{id}/accept` - Принять заказ
- `GET /api/courier/orders/my` - Мои заказы
- `PATCH /api/courier/orders/{id}/status` - Обновить статус
- `GET /api/courier/balance` - Баланс
- `GET /api/courier/transactions` - История транзакций
- `POST /api/courier/withdraw` - Вывод средств

## Аутентификация

Все защищенные эндпоинты требуют JWT токен в заголовке:

```
Authorization: Bearer <your-token>
```

## Тестирование в режиме разработки

В режиме `DEBUG=True` SMS коды не отправляются, а выводятся в консоль.

## Примечания для продакшена

1. Измените `SECRET_KEY` на случайную строку
2. Настройте реальную отправку SMS
3. Используйте Redis для хранения SMS кодов
4. Настройте CORS для конкретных доменов
5. Добавьте rate limiting
6. Используйте HTTPS
7. Настройте логирование
8. Добавьте мониторинг

## TODO (не реализовано в MVP)

- [ ] Списки лекарств (Lists)
- [ ] Call-оператор страница
- [ ] Админ панель для добавления лекарств
- [ ] WebSocket для real-time обновлений заказов
- [ ] Голосовой ввод
- [ ] AI парсинг текста для оператора
- [ ] Онлайн оплата
- [ ] Push уведомления
- [ ] Подтверждение email/phone