from typing import List, Dict, Optional, Any
from decimal import Decimal
from datetime import datetime, timedelta
from dataclasses import dataclass
from ...domain.entities import Product, ProductId, CategoryId
from ...interfaces import IProductRepository, ICategoryRepository
from ...dtos.product_dtos import ProductListOutDTO


@dataclass
class InventoryReportItem:
    """Элемент отчета по инвентаризации"""
    product_id: int
    sku: str
    name: str
    category_name: str
    current_stock: int
    stock_value: Decimal
    days_since_last_sale: Optional[int]
    stock_status: str  # 'in_stock', 'low_stock', 'out_of_stock', 'overstock'
    recommended_action: str


@dataclass
class InventorySummary:
    """Сводка по инвентаризации"""
    total_products: int
    in_stock_products: int
    low_stock_products: int
    out_of_stock_products: int
    overstock_products: int
    total_stock_value: Decimal
    categories_breakdown: Dict[str, Dict[str, Any]]


class ProductInventoryService:
    """Use-case: Инвентаризация и анализ остатков"""

    def __init__(self, product_repo: IProductRepository, category_repo: ICategoryRepository):
        self._product_repo = product_repo
        self._category_repo = category_repo

    def generate_inventory_report(
        self,
        category_id: Optional[int] = None,
        include_inactive: bool = False,
        low_stock_threshold: int = 10,
        overstock_threshold: int = 1000
    ) -> Dict[str, Any]:
        """
        Генерирует отчет по инвентаризации
        
        Args:
            category_id: ID категории для фильтрации (None = все)
            include_inactive: Включать неактивные товары
            low_stock_threshold: Порог низких остатков
            overstock_threshold: Порог избытка товара
        """
        # Получаем продукты
        if category_id:
            products = self._product_repo.list_by_category(CategoryId(category_id))
        else:
            products = self._product_repo.list_all()

        if not include_inactive:
            products = [p for p in products if p.is_active]

        # Анализируем каждый продукт
        report_items = []
        summary_data = {
            'total_products': 0,
            'in_stock_products': 0,
            'low_stock_products': 0,
            'out_of_stock_products': 0,
            'overstock_products': 0,
            'total_stock_value': Decimal('0'),
            'categories_breakdown': {}
        }

        for product in products:
            item = self._analyze_product_inventory(
                product, low_stock_threshold, overstock_threshold
            )
            report_items.append(item)

            # Обновляем сводку
            summary_data['total_products'] += 1
            summary_data['total_stock_value'] += item.stock_value

            if item.stock_status == 'in_stock':
                summary_data['in_stock_products'] += 1
            elif item.stock_status == 'low_stock':
                summary_data['low_stock_products'] += 1
            elif item.stock_status == 'out_of_stock':
                summary_data['out_of_stock_products'] += 1
            elif item.stock_status == 'overstock':
                summary_data['overstock_products'] += 1

            # Группируем по категориям
            cat_name = item.category_name
            if cat_name not in summary_data['categories_breakdown']:
                summary_data['categories_breakdown'][cat_name] = {
                    'total_products': 0,
                    'total_stock_value': Decimal('0'),
                    'in_stock': 0,
                    'low_stock': 0,
                    'out_of_stock': 0,
                    'overstock': 0
                }

            cat_data = summary_data['categories_breakdown'][cat_name]
            cat_data['total_products'] += 1
            cat_data['total_stock_value'] += item.stock_value
            cat_data[item.stock_status.replace('_stock', '')] += 1

        # Создаем объекты для сериализации
        summary = InventorySummary(**summary_data)

        return {
            'summary': summary,
            'items': report_items,
            'generated_at': datetime.now(),
            'parameters': {
                'category_id': category_id,
                'include_inactive': include_inactive,
                'low_stock_threshold': low_stock_threshold,
                'overstock_threshold': overstock_threshold
            }
        }

    def get_low_stock_products(
        self,
        threshold: int = 10,
        category_id: Optional[int] = None
    ) -> List[ProductListOutDTO]:
        """
        Получает список товаров с низкими остатками
        """
        if category_id:
            products = self._product_repo.list_by_category(CategoryId(category_id))
        else:
            products = self._product_repo.list_active()

        low_stock_products = [
            p for p in products 
            if p.is_active and 0 < p.stock <= threshold
        ]

        return [self._product_to_list_dto(p) for p in low_stock_products]

    def get_out_of_stock_products(
        self,
        category_id: Optional[int] = None
    ) -> List[ProductListOutDTO]:
        """
        Получает список товаров, отсутствующих на складе
        """
        if category_id:
            products = self._product_repo.list_by_category(CategoryId(category_id))
        else:
            products = self._product_repo.list_active()

        out_of_stock_products = [
            p for p in products 
            if p.is_active and p.stock == 0
        ]

        return [self._product_to_list_dto(p) for p in out_of_stock_products]

    def get_overstock_products(
        self,
        threshold: int = 1000,
        category_id: Optional[int] = None
    ) -> List[ProductListOutDTO]:
        """
        Получает список товаров с избыточными остатками
        """
        if category_id:
            products = self._product_repo.list_by_category(CategoryId(category_id))
        else:
            products = self._product_repo.list_active()

        overstock_products = [
            p for p in products 
            if p.is_active and p.stock > threshold
        ]

        return [self._product_to_list_dto(p) for p in overstock_products]

    def calculate_stock_value_by_category(self) -> Dict[str, Decimal]:
        """
        Рассчитывает стоимость остатков по категориям
        """
        all_products = self._product_repo.list_active()
        category_values = {}

        for product in all_products:
            category_name = product.category.name
            stock_value = product.price.amount * product.stock

            if category_name not in category_values:
                category_values[category_name] = Decimal('0')
            
            category_values[category_name] += stock_value

        return category_values

    def suggest_reorder_quantities(
        self,
        days_forecast: int = 30,
        safety_stock_days: int = 7
    ) -> List[Dict[str, Any]]:
        """
        Предлагает количества для дозаказа товаров
        
        Args:
            days_forecast: На сколько дней вперед планировать
            safety_stock_days: Страховой запас в днях
        """
        low_stock_products = self.get_low_stock_products()
        out_of_stock_products = self.get_out_of_stock_products()

        reorder_suggestions = []

        for product_dto in low_stock_products + out_of_stock_products:
            # Получаем полную информацию о продукте
            product = self._product_repo.get_by_id(ProductId(product_dto.id))
            
            # Примерный расчет на основе текущих остатков
            # В реальном проекте здесь была бы интеграция с данными о продажах
            estimated_daily_sales = max(1, (100 - product.stock) / 30)  # Простая эвристика
            
            forecast_demand = estimated_daily_sales * days_forecast
            safety_stock = estimated_daily_sales * safety_stock_days
            suggested_quantity = int(forecast_demand + safety_stock - product.stock)

            if suggested_quantity > 0:
                reorder_suggestions.append({
                    'product_id': product.id.value,
                    'sku': product.sku,
                    'name': product.name,
                    'current_stock': product.stock,
                    'suggested_quantity': suggested_quantity,
                    'estimated_daily_sales': round(estimated_daily_sales, 2),
                    'forecast_days': days_forecast,
                    'safety_stock_days': safety_stock_days,
                    'total_cost': product.cost_price.amount * suggested_quantity if product.cost_price else None
                })

        return sorted(reorder_suggestions, key=lambda x: x['suggested_quantity'], reverse=True)

    def _analyze_product_inventory(
        self,
        product: Product,
        low_stock_threshold: int,
        overstock_threshold: int
    ) -> InventoryReportItem:
        """Анализирует инвентарь конкретного продукта"""
        
        # Определяем статус остатков
        if product.stock == 0:
            stock_status = 'out_of_stock'
            recommended_action = 'Срочно пополнить остатки'
        elif product.stock <= low_stock_threshold:
            stock_status = 'low_stock'
            recommended_action = 'Рассмотреть дозаказ'
        elif product.stock > overstock_threshold:
            stock_status = 'overstock'
            recommended_action = 'Рассмотреть распродажу'
        else:
            stock_status = 'in_stock'
            recommended_action = 'Нормальный уровень'

        # Рассчитываем стоимость остатков
        stock_value = product.price.amount * product.stock

        return InventoryReportItem(
            product_id=product.id.value,
            sku=product.sku,
            name=product.name,
            category_name=product.category.name,
            current_stock=product.stock,
            stock_value=stock_value,
            days_since_last_sale=None,  # TODO: Интеграция с данными продаж
            stock_status=stock_status,
            recommended_action=recommended_action
        )

    def _product_to_list_dto(self, product: Product) -> ProductListOutDTO:
        """Преобразует доменную сущность в DTO для списка"""
        return ProductListOutDTO(
            id=product.id.value,
            name=product.name,
            slug=product.slug,
            sku=product.sku,
            price=product.price.amount,
            sale_price=product.sale_price.amount if product.sale_price else None,
            stock=product.stock,
            is_active=product.is_active,
            primary_image=None,  # TODO: Получить главное изображение
            category_name=product.category.name,
            brand_name=product.brand.name if product.brand else None
        ) 