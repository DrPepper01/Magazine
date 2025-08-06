# Catalog API Documentation

## Обзор

Приложение `catalog` предоставляет API для управления каталогом товаров интернет-магазина, включая категории, продукты и изображения. Архитектура основана на принципах Clean Architecture и DDD.

## Архитектура

### Слои приложения:

1. **Presentation (Views)** - HTTP API endpoints, сериализация
2. **Application (Services)** - Use cases, бизнес-логика
3. **Domain (Entities)** - Доменные сущности и правила
4. **Infrastructure (Repositories)** - Доступ к данным

### Основные компоненты:

- **DTOs** - Data Transfer Objects для передачи данных между слоями
- **Domain Entities** - Доменные сущности с бизнес-логикой
- **Repository Interfaces** - Контракты для доступа к данным
- **Services** - Use cases с бизнес-логикой
- **ViewSets** - REST API endpoints

---

## API Endpoints

### Категории (Categories)

#### Базовые операции

```bash
# Создание категории
POST /api/catalog/categories/
{
  "name": "Электроника",
  "slug": "electronics",
  "description": "Товары электроники",
  "parent_id": null,
  "is_active": true,
  "position": 0,
  "icon_url": "https://example.com/icon.png"
}

# Список категорий
GET /api/catalog/categories/

# Детали категории
GET /api/catalog/categories/{id}/

# Обновление категории
PUT /api/catalog/categories/{id}/
{
  "name": "Обновленное название",
  "description": "Новое описание"
}
```

#### Специальные операции

```bash
# Деактивация категории
POST /api/catalog/categories/{id}/deactivate/
{
  "cascade": true,  # деактивировать дочерние
  "force": false    # принудительно (игнорировать активные товары)
}

# Дерево категорий
GET /api/catalog/categories/tree/
?include_inactive=false&max_depth=3&parent_id=1

# Путь категории (хлебные крошки)
GET /api/catalog/categories/{id}/path/

# Перемещение категории
POST /api/catalog/categories/{id}/move/
{
  "new_parent_id": 2,
  "new_position": 5
}

# Переупорядочивание дочерних категорий
POST /api/catalog/categories/reorder/
{
  "parent_id": 1,
  "ordered_category_ids": [3, 1, 4, 2]
}

# Статистика категории
GET /api/catalog/categories/{id}/stats/

# Общая статистика каталога
GET /api/catalog/categories/overview_stats/
```

---

### Продукты (Products)

#### Базовые операции

```bash
# Создание продукта
POST /api/catalog/products/
{
  "name": "iPhone 15",
  "sku": "IPHONE15-128",
  "category_id": 1,
  "brand_id": 2,
  "description": "Новый iPhone 15",
  "price": "79999.00",
  "sale_price": "74999.00",
  "cost_price": "60000.00",
  "stock": 50,
  "attributes": [
    {"name": "Цвет", "value": "Черный"},
    {"name": "Память", "value": "128GB"}
  ],
  "is_active": true
}

# Список продуктов с фильтрацией
GET /api/catalog/products/
?category_id=1&min_price=1000&max_price=50000&in_stock=true
&page=1&per_page=20&ordering=-created_at

# Детали продукта
GET /api/catalog/products/{id}/

# Обновление продукта
PUT /api/catalog/products/{id}/
{
  "name": "Обновленное название",
  "price": "85000.00"
}

# Удаление продукта
DELETE /api/catalog/products/{id}/
```

#### Специальные операции

```bash
# Обновление остатков
POST /api/catalog/products/{id}/update_stock/
{
  "quantity_delta": -5,    # изменение остатка
  "allow_negative": false
}

# Обновление цен
POST /api/catalog/products/{id}/update_price/
{
  "price": "85000.00",
  "sale_price": "80000.00",
  "cost_price": "65000.00"
}

# Деактивация продукта
POST /api/catalog/products/{id}/deactivate/
{
  "force": false,
  "reason": "Снят с производства"
}
```

#### Массовые операции

```bash
# Массовое обновление цен
POST /api/catalog/products/bulk_update_prices/
{
  "updates": [
    {"id": 1, "price": "1500.00", "sale_price": "1200.00"},
    {"id": 2, "price": "2000.00"}
  ],
  "fail_fast": false
}

# Массовое изменение категорий
POST /api/catalog/products/bulk_update_categories/
{
  "updates": [
    {"id": 1, "category_id": 5},
    {"id": 2, "category_id": 5}
  ],
  "fail_fast": false
}

# Массовое обновление остатков
POST /api/catalog/products/bulk_update_stock/
{
  "updates": [
    {"id": 1, "stock": 100},           # установить остаток
    {"id": 2, "stock_delta": -10}      # изменить остаток
  ],
  "fail_fast": false
}

# Массовая деактивация
POST /api/catalog/products/bulk_deactivate/
{
  "product_ids": [1, 2, 3],
  "force": false,
  "reason": "Массовое снятие с продажи"
}
```

#### Инвентаризация

```bash
# Отчет по инвентаризации
GET /api/catalog/products/inventory_report/
?category_id=1&include_inactive=false
&low_stock_threshold=10&overstock_threshold=1000

# Товары с низкими остатками
GET /api/catalog/products/low_stock/
?threshold=10&category_id=1

# Товары без остатков
GET /api/catalog/products/out_of_stock/
?category_id=1

# Товары с избыточными остатками
GET /api/catalog/products/overstock/
?threshold=1000&category_id=1
```

---

### Изображения продуктов (Product Images)

```bash
# Добавление изображения
POST /api/catalog/product-images/
{
  "product_id": 1,
  "image": [файл],
  "alt_text": "Главное фото товара",
  "position": 0,
  "is_primary": true
}

# Список изображений продукта
GET /api/catalog/product-images/?product_id=1

# Обновление метаданных изображения
PUT /api/catalog/product-images/{id}/
{
  "alt_text": "Обновленный alt текст",
  "position": 1,
  "is_primary": false
}

# Удаление изображения
DELETE /api/catalog/product-images/{id}/

# Установка главного изображения
POST /api/catalog/product-images/set_primary/
{
  "product_id": 1,
  "image_id": 5
}

# Переупорядочивание изображений
POST /api/catalog/product-images/reorder/
{
  "product_id": 1,
  "ordered_image_ids": [3, 1, 4, 2]
}
```

---

## Структуры данных

### CategoryDetailOutDTO

```json
{
  "id": 1,
  "name": "Электроника",
  "slug": "electronics",
  "description": "Товары электроники",
  "parent_id": null,
  "parent_name": null,
  "is_active": true,
  "position": 0,
  "icon_url": "https://example.com/icon.png",
  "children_count": 5,
  "products_count": 120,
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z"
}
```

### ProductDetailOutDTO

```json
{
  "id": 1,
  "name": "iPhone 15",
  "slug": "iphone-15",
  "sku": "IPHONE15-128",
  "barcode": "1234567890123",
  "description": "Новый iPhone 15",
  "price": "79999.00",
  "sale_price": "74999.00",
  "cost_price": "60000.00",
  "stock": 50,
  "is_active": true,
  "category_id": 1,
  "category_name": "Смартфоны",
  "brand_id": 2,
  "brand_name": "Apple",
  "attributes": [
    {"name": "Цвет", "value": "Черный"},
    {"name": "Память", "value": "128GB"}
  ],
  "images": [
    {
      "id": 1,
      "url": "/media/products/iphone15_1.jpg",
      "alt_text": "iPhone 15 вид спереди",
      "position": 0,
      "is_primary": true
    }
  ],
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z"
}
```

### BulkUpdateResult

```json
{
  "total_processed": 10,
  "success_count": 8,
  "failure_count": 2,
  "successful": [
    // массив ProductDetailOutDTO
  ],
  "failed": [
    {
      "product_id": 999,
      "error": "Продукт с ID 999 не найден"
    }
  ]
}
```

### InventoryReport

```json
{
  "summary": {
    "total_products": 1000,
    "in_stock_products": 850,
    "low_stock_products": 100,
    "out_of_stock_products": 50,
    "overstock_products": 20,
    "total_stock_value": "15000000.00",
    "categories_breakdown": {
      "Электроника": {
        "total_products": 300,
        "total_stock_value": "8000000.00",
        "in_stock": 250,
        "low_stock": 30,
        "out_of_stock": 20,
        "overstock": 5
      }
    }
  },
  "items": [
    {
      "product_id": 1,
      "sku": "IPHONE15-128",
      "name": "iPhone 15",
      "category_name": "Смартфоны",
      "current_stock": 5,
      "stock_value": "399995.00",
      "days_since_last_sale": null,
      "stock_status": "low_stock",
      "recommended_action": "Рассмотреть дозаказ"
    }
  ],
  "generated_at": "2024-01-15T10:00:00Z",
  "parameters": {
    "category_id": null,
    "include_inactive": false,
    "low_stock_threshold": 10,
    "overstock_threshold": 1000
  }
}
```

---

## Коды ошибок

### Общие ошибки

- `400 Bad Request` - Некорректные данные запроса
- `404 Not Found` - Ресурс не найден
- `500 Internal Server Error` - Внутренняя ошибка сервера

### Бизнес-ошибки

#### Категории
- `CategoryAlreadyExistsError` - Категория с таким именем уже существует
- `ParentCategoryNotFoundError` - Родительская категория не найдена
- `CircularReferenceError` - Обнаружена циклическая ссылка в иерархии
- `CategoryHasActiveProductsError` - Категория содержит активные товары

#### Продукты
- `ProductAlreadyExistsError` - Продукт с таким SKU уже существует
- `CategoryNotAvailableError` - Категория недоступна или неактивна
- `InvalidPriceError` - Некорректные цены
- `InsufficientStockError` - Недостаточно товара на складе
- `ProductHasActiveReferencesError` - Продукт имеет активные ссылки

#### Изображения
- `ImageValidationError` - Ошибка валидации изображения
- `ImageNotFoundError` - Изображение не найдено

---

## Валидации

### Ограничения

- **SKU**: только буквы, цифры, дефисы и подчеркивания
- **Цены**: sale_price < price, cost_price >= 0
- **Изображения**: максимум 10 изображений на продукт, размер до 5MB
- **Главное изображение**: только одно is_primary=True на продукт

### Автогенерация

- **slug**: автоматически генерируется из названия если не указан
- **SKU**: приводится к верхнему регистру

---

## Оптимизация производительности

### Запросы к БД

- Используется `select_related()` для связанных моделей
- Применяется `prefetch_related()` для обратных связей
- Добавлены индексы на часто используемые поля

### Пагинация

Все списки поддерживают пагинацию:
```bash
GET /api/catalog/products/?page=1&per_page=20
```

### Фильтрация

Оптимизированная фильтрация на уровне БД:
```bash
GET /api/catalog/products/?category_id=1&in_stock=true&min_price=1000
```

---

## Примеры использования

### Создание товара с изображениями

```bash
# 1. Создать продукт
POST /api/catalog/products/
{
  "name": "Новый товар",
  "sku": "NEW001",
  "category_id": 1,
  "price": "1000.00"
}

# 2. Добавить изображения
POST /api/catalog/product-images/
{
  "product_id": 1,
  "image": [файл],
  "is_primary": true
}

# 3. Добавить дополнительные изображения
POST /api/catalog/product-images/
{
  "product_id": 1,
  "image": [файл],
  "position": 1
}
```

### Массовое обновление цен

```bash
POST /api/catalog/products/bulk_update_prices/
{
  "updates": [
    {"id": 1, "price": "1200.00"},
    {"id": 2, "sale_price": "900.00"},
    {"id": 3, "price": "1500.00", "sale_price": "1200.00"}
  ],
  "fail_fast": false
}
```

### Построение каталога

```bash
# 1. Получить дерево категорий
GET /api/catalog/categories/tree/

# 2. Получить товары категории
GET /api/catalog/products/?category_id=1&page=1

# 3. Получить детали товара
GET /api/catalog/products/1/

# 4. Получить изображения товара
GET /api/catalog/product-images/?product_id=1
``` 