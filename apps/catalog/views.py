from rest_framework.viewsets import ViewSet
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404

from .serializers import (
    # Category serializers
    CategoryCreateSerializer,
    CategoryUpdateSerializer,
    CategoryListSerializer,
    CategoryDetailSerializer,
    CategoryDeactivateSerializer,
    CategoryTreeSerializer,
    CategoryTreeFilterSerializer,
    CategoryMoveSerializer,
    CategoryReorderSerializer,
    CategoryStatsSerializer,
    CategoryOverviewStatsSerializer,
    # Product Input serializers
    ProductCreateSerializer,
    ProductUpdateSerializer,
    ProductStockUpdateSerializer,
    ProductFilterSerializer,
    # Product Output serializers
    ProductDetailSerializer,
    ProductListSerializer,
    # Product Image serializers
    ProductImageCreateSerializer,
    ProductImageUpdateSerializer,
    ProductImageSerializer,
    ProductImageReorderSerializer,
    ProductImageSetPrimarySerializer,
    # Bulk Operations serializers
    BulkUpdatePricesSerializer,
    BulkUpdateCategoriesSerializer,
    BulkUpdateStockSerializer,
    BulkDeactivateSerializer,
    BulkResultSerializer,
    # Inventory serializers
    InventoryReportSerializer,
    InventoryItemSerializer,
    InventorySummarySerializer,
)

# Category services
from .services.category.create_category import (
    CreateCategoryService,
    CategoryAlreadyExistsError,
    ParentCategoryNotFoundError,
)
from .services.category.update_category import (
    UpdateCategoryService,
    CategoryNotFoundError,
    CircularReferenceError,
)
from .services.category.deactivate_category import (
    DeactivateCategoryService,
    CategoryHasActiveProductsError,
)
from .services.category.get_category_tree import GetCategoryTreeService
from .services.category.move_category import (
    MoveCategoryService,
    CategoryNotFoundError as MoveCategoryNotFoundError,
    CircularReferenceError as MoveCategoryCircularReferenceError,
)
from .services.category.category_stats import (
    CategoryStatsService,
    CategoryStatsOutDTO,
    CategoryOverviewStatsOutDTO,
)

# Product services
from .services.product.create_product import (
    CreateProductService,
    ProductAlreadyExistsError,
    CategoryNotAvailableError,
    InvalidPriceError,
)
from .services.product.update_product_stock import (
    UpdateProductStockService,
    InsufficientStockError,
)
from .services.product.search_products import SearchProductsService
from .services.product.update_product_price import (
    UpdateProductPriceService,
    ProductNotFoundError as PriceProductNotFoundError,
    InvalidPriceError as PriceInvalidPriceError,
)
from .services.product.deactivate_product import (
    DeactivateProductService,
    ProductNotFoundError as DeactivateProductNotFoundError,
    ProductHasActiveReferencesError,
)
from .services.product.manage_product_images import (
    ManageProductImagesService,
    ProductNotFoundError as ImageProductNotFoundError,
    ImageNotFoundError,
    ImageValidationError,
)
from .services.product.bulk_update_products import (
    BulkUpdateProductsService,
    BulkOperationError,
    BulkUpdateResult,
)
from .services.product.product_inventory import (
    ProductInventoryService,
    InventoryReportItem,
    InventorySummary,
)

# Repositories
from .repos.django_category_repository import DjangoCategoryRepository
from .repos.django_product_repository import DjangoProductRepository

# DTOs
from .dtos.category_dtos import (
    CategoryCreateInDTO,
    CategoryUpdateInDTO,
    CategoryDetailOutDTO,
)
from .domain.entities import CategoryId, ProductId, BrandId
from .dtos.product_dtos import (
    ProductCreateInDTO,
    ProductDetailOutDTO,
    ProductUpdateInDTO,
)
from .dtos.filter_dtos import ProductFilterInDTO


class CategoryViewSet(ViewSet):
    """ViewSet для работы с категориями"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Инициализируем репозитории
        category_repo = DjangoCategoryRepository()
        product_repo = DjangoProductRepository()
        
        # Инициализируем сервисы
        self.create_category_service = CreateCategoryService(category_repo)
        self.update_category_service = UpdateCategoryService(category_repo)
        self.deactivate_category_service = DeactivateCategoryService(category_repo, product_repo)
        self.get_tree_service = GetCategoryTreeService(category_repo)
        self.move_category_service = MoveCategoryService(category_repo)
        self.stats_service = CategoryStatsService(category_repo, product_repo)

    def create(self, request):
        """Создание новой категории"""
        serializer = CategoryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Создаем DTO из валидных данных
            dto = CategoryCreateInDTO(**serializer.validated_data)
            
            # Вызываем сервис
            result = self.create_category_service.execute(dto)
            
            # Сериализуем результат для ответа
            response_serializer = CategoryDetailSerializer(result)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )
            
        except CategoryAlreadyExistsError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ParentCategoryNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    def list(self, request):
        """Получение списка категорий"""
        # Здесь можно добавить фильтрацию, пока возвращаем все активные
        category_repo = DjangoCategoryRepository()
        categories = category_repo.list_active()
        
        # Преобразуем в DTOs
        categories_data = [
            CategoryDetailOutDTO(
                id=cat.id.value,
                name=cat.name,
                slug=cat.slug,
                description=cat.description,
                parent_id=cat.parent_id.value if cat.parent_id else None,
                parent_name=cat.parent.name if cat.parent else None,
                is_active=cat.is_active,
                position=cat.position,
                icon_url=cat.icon_url,
                children_count=cat.children_count,
                products_count=cat.products_count,
                created_at=cat.created_at,
                updated_at=cat.updated_at
            )
            for cat in categories
        ]
        
        # Сериализуем результат
        response_serializer = CategoryListSerializer(categories_data, many=True)
        return Response(response_serializer.data)

    def retrieve(self, request, pk=None):
        """Получение категории по ID"""
        category_repo = DjangoCategoryRepository()
        category = category_repo.get_by_id(CategoryId(pk))
        
        if not category:
            return Response(
                {"error": f"Категория с ID {pk} не найдена"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Преобразуем в DTO
        category_data = CategoryDetailOutDTO(
            id=category.id.value,
            name=category.name,
            slug=category.slug,
            description=category.description,
            parent_id=category.parent_id.value if category.parent_id else None,
            parent_name=category.parent.name if category.parent else None,
            is_active=category.is_active,
            position=category.position,
            icon_url=category.icon_url,
            children_count=category.children_count,
            products_count=category.products_count,
            created_at=category.created_at,
            updated_at=category.updated_at
        )
        
        response_serializer = CategoryDetailSerializer(category_data)
        return Response(response_serializer.data)

    def update(self, request, pk=None):
        """Обновление категории"""
        serializer = CategoryUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Создаем DTO из валидных данных
            dto = CategoryUpdateInDTO(**serializer.validated_data)
            
            # Вызываем сервис
            result = self.update_category_service.execute(int(pk), dto)
            
            # Сериализуем результат для ответа
            response_serializer = CategoryDetailSerializer(result)
            return Response(response_serializer.data)
            
        except CategoryNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except CategoryAlreadyExistsError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except CircularReferenceError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Деактивация категории"""
        serializer = CategoryDeactivateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Вызываем сервис
            result = self.deactivate_category_service.execute(
                category_id=int(pk),
                cascade=serializer.validated_data.get('cascade', True),
                force=serializer.validated_data.get('force', False)
            )
            
            # Сериализуем результат
            response_serializer = CategoryDetailSerializer(result)
            return Response(response_serializer.data)
            
        except CategoryNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except CategoryHasActiveProductsError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """Получение дерева категорий"""
        # Валидируем параметры
        filter_serializer = CategoryTreeFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        # Получаем дерево
        tree = self.get_tree_service.execute(
            include_inactive=filter_serializer.validated_data.get('include_inactive', False),
            max_depth=filter_serializer.validated_data.get('max_depth'),
            parent_id=filter_serializer.validated_data.get('parent_id')
        )

        # Сериализуем результат  
        response_serializer = CategoryTreeSerializer(tree, many=True)
        return Response(response_serializer.data)

    @action(detail=True, methods=['get'])
    def path(self, request, pk=None):
        """Получение пути категории (хлебные крошки)"""
        try:
            path = self.get_tree_service.get_category_path(int(pk))
            response_serializer = CategoryDetailSerializer(path, many=True)
            return Response(response_serializer.data)
        except ValueError:
            return Response(
                {"error": "Категория не найдена"},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def move(self, request, pk=None):
        """Перемещение категории в иерархии"""
        serializer = CategoryMoveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.move_category_service.execute(
                category_id=int(pk),
                new_parent_id=serializer.validated_data.get('new_parent_id'),
                new_position=serializer.validated_data.get('new_position')
            )
            
            response_serializer = CategoryDetailSerializer(result)
            return Response(response_serializer.data)
            
        except MoveCategoryNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except MoveCategoryCircularReferenceError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def reorder(self, request):
        """Переупорядочивание дочерних категорий"""
        serializer = CategoryReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.move_category_service.reorder_siblings(
                parent_id=serializer.validated_data.get('parent_id'),
                ordered_category_ids=serializer.validated_data['ordered_category_ids']
            )
            
            response_serializer = CategoryDetailSerializer(result, many=True)
            return Response(response_serializer.data)
            
        except MoveCategoryNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Статистика по категории"""
        try:
            stats = self.stats_service.get_category_stats(int(pk))
            
            # Преобразуем в словарь для сериализации
            stats_dict = {
                "category": {
                    "id": stats.category.id,
                    "name": stats.category.name,
                    "slug": stats.category.slug,
                    "description": stats.category.description,
                    "parent_id": stats.category.parent_id,
                    "parent_name": stats.category.parent_name,
                    "is_active": stats.category.is_active,
                    "position": stats.category.position,
                    "icon_url": stats.category.icon_url,
                    "children_count": stats.category.children_count,
                    "products_count": stats.category.products_count,
                    "created_at": stats.category.created_at,
                    "updated_at": stats.category.updated_at
                },
                "direct_products_count": stats.direct_products_count,
                "total_products_count": stats.total_products_count,
                "active_products_count": stats.active_products_count,
                "inactive_products_count": stats.inactive_products_count,
                "total_stock_value": stats.total_stock_value,
                "average_product_price": stats.average_product_price,
                "subcategories_count": stats.subcategories_count,
                "max_depth": stats.max_depth
            }
            
            response_serializer = CategoryStatsSerializer(stats_dict)
            return Response(response_serializer.data)
            
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    def overview_stats(self, request):
        """Общая статистика по каталогу"""
        stats = self.stats_service.get_overview_stats()
        
        # Преобразуем в словарь для сериализации
        stats_dict = {
            "total_categories": stats.total_categories,
            "active_categories": stats.active_categories,
            "inactive_categories": stats.inactive_categories,
            "root_categories": stats.root_categories,
            "max_hierarchy_depth": stats.max_hierarchy_depth,
            "categories_with_products": stats.categories_with_products,
            "empty_categories": stats.empty_categories,
            "most_popular_categories": [
                {
                    "id": cat.id,
                    "name": cat.name,
                    "slug": cat.slug,
                    "description": cat.description,
                    "parent_id": cat.parent_id,
                    "parent_name": cat.parent_name,
                    "is_active": cat.is_active,
                    "position": cat.position,
                    "icon_url": cat.icon_url,
                    "children_count": cat.children_count,
                    "products_count": cat.products_count,
                    "created_at": cat.created_at,
                    "updated_at": cat.updated_at
                }
                for cat in stats.most_popular_categories
            ],
            "largest_categories": [
                {
                    "id": cat.id,
                    "name": cat.name,
                    "slug": cat.slug,
                    "description": cat.description,
                    "parent_id": cat.parent_id,
                    "parent_name": cat.parent_name,
                    "is_active": cat.is_active,
                    "position": cat.position,
                    "icon_url": cat.icon_url,
                    "children_count": cat.children_count,
                    "products_count": cat.products_count,
                    "created_at": cat.created_at,
                    "updated_at": cat.updated_at
                }
                for cat in stats.largest_categories
            ]
        }
        
        response_serializer = CategoryOverviewStatsSerializer(stats_dict)
        return Response(response_serializer.data)


class ProductViewSet(ViewSet):
    """ViewSet для работы с продуктами"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Инициализируем репозитории
        product_repo = DjangoProductRepository()
        category_repo = DjangoCategoryRepository()
        
        # Инициализируем сервисы
        self.create_product_service = CreateProductService(product_repo, category_repo)
        self.update_stock_service = UpdateProductStockService(product_repo)
        self.search_products_service = SearchProductsService(product_repo)
        self.update_price_service = UpdateProductPriceService(product_repo, category_repo)
        self.deactivate_product_service = DeactivateProductService(product_repo)
        self.bulk_update_service = BulkUpdateProductsService(product_repo, category_repo)
        self.inventory_service = ProductInventoryService(product_repo, category_repo)
        # Сохраняем репозитории для использования в других методах
        self.product_repo = product_repo
        self.category_repo = category_repo

    def create(self, request):
        """Создание нового продукта"""
        # Валидируем входные данные через сериализатор
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Создаем DTO из валидных данных
            dto = ProductCreateInDTO(**serializer.validated_data)
            
            # Вызываем сервис
            result = self.create_product_service.execute(dto)
            
            # Сериализуем результат для ответа
            response_serializer = ProductDetailSerializer(result)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )
            
        except ProductAlreadyExistsError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except CategoryNotAvailableError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except InvalidPriceError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def list(self, request):
        """Получение списка продуктов с фильтрацией"""
        # Валидируем параметры фильтрации
        filter_serializer = ProductFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        # Создаем DTO для фильтрации
        filter_dto = ProductFilterInDTO(**filter_serializer.validated_data)
        
        # Получаем отфильтрованные продукты
        result = self.search_products_service.execute(filter_dto)
        
        # Сериализуем результат
        response_serializer = ProductListSerializer(result.items, many=True)
        
        return Response({
            'items': response_serializer.data,
            'total_items': result.total_items,
            'page': result.page,
            'per_page': result.per_page,
            'total_pages': result.total_pages,
        })

    def retrieve(self, request, pk=None):
        """Получение продукта по ID"""
        product = self.product_repo.get_by_id(ProductId(int(pk)))
        
        if not product:
            return Response(
                {"error": f"Продукт с ID {pk} не найден"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Преобразуем в DTO
        product_data = ProductDetailOutDTO(
            id=product.id.value,
            name=product.name,
            slug=product.slug,
            sku=product.sku,
            barcode=product.barcode,
            description=product.description,
            price=product.price.amount,
            sale_price=product.sale_price.amount if product.sale_price else None,
            cost_price=product.cost_price.amount if product.cost_price else None,
            stock=product.stock,
            is_active=product.is_active,
            category_id=product.category_id.value,
            category_name=product.category.name,
            brand_id=product.brand_id.value if product.brand_id else None,
            brand_name=product.brand.name if product.brand else None,
            attributes=product.attributes,
            images=product.images,
            created_at=product.created_at,
            updated_at=product.updated_at
        )
        
        response_serializer = ProductDetailSerializer(product_data)
        return Response(response_serializer.data)

    def update(self, request, pk=None):
        """Обновление продукта"""
        serializer = ProductUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Получаем существующий продукт
            existing_product = self.product_repo.get_by_id(ProductId(int(pk)))
            if not existing_product:
                return Response(
                    {"error": f"Продукт с ID {pk} не найден"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Создаем DTO из валидных данных
            dto = ProductUpdateInDTO(**serializer.validated_data)
            
            # Обновляем продукт (пока простое обновление через репозиторий)
            # TODO: Создать UpdateProductService для более сложной логики
            updated_product = self._update_product_simple(existing_product, dto)
            
            # Преобразуем в DTO для ответа
            result = ProductDetailOutDTO(
                id=updated_product.id.value,
                name=updated_product.name,
                slug=updated_product.slug,
                sku=updated_product.sku,
                barcode=updated_product.barcode,
                description=updated_product.description,
                price=updated_product.price.amount,
                sale_price=updated_product.sale_price.amount if updated_product.sale_price else None,
                cost_price=updated_product.cost_price.amount if updated_product.cost_price else None,
                stock=updated_product.stock,
                is_active=updated_product.is_active,
                category_id=updated_product.category_id.value,
                category_name=updated_product.category.name,
                brand_id=updated_product.brand_id.value if updated_product.brand_id else None,
                brand_name=updated_product.brand.name if updated_product.brand else None,
                attributes=updated_product.attributes,
                images=updated_product.images,
                created_at=updated_product.created_at,
                updated_at=updated_product.updated_at
            )
            
            response_serializer = ProductDetailSerializer(result)
            return Response(response_serializer.data)
            
        except InvalidPriceError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except CategoryNotAvailableError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def destroy(self, request, pk=None):
        """Удаление продукта"""
        product = self.product_repo.get_by_id(ProductId(int(pk)))
        
        if not product:
            return Response(
                {"error": f"Продукт с ID {pk} не найден"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Удаляем продукт
        self.product_repo.delete(ProductId(int(pk)))
        
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _update_product_simple(self, existing_product, dto):
        """Простое обновление продукта (временная реализация)"""
        from web_app.apps.catalog.domain.entities import Product, Money
        
        # Проверяем доступность категории если она изменилась
        if dto.category_id and dto.category_id != existing_product.category_id.value:
            category = self.category_repo.get_by_id(CategoryId(dto.category_id))
            if not category:
                raise CategoryNotAvailableError(f"Категория с ID {dto.category_id} не найдена")
            if not category.is_active:
                raise CategoryNotAvailableError(f"Категория '{category.name}' неактивна")

        # Валидируем цены
        new_price = dto.price if dto.price is not None else existing_product.price.amount
        new_sale_price = dto.sale_price if dto.sale_price is not None else (existing_product.sale_price.amount if existing_product.sale_price else None)
        new_cost_price = dto.cost_price if dto.cost_price is not None else (existing_product.cost_price.amount if existing_product.cost_price else None)
        
        self._validate_prices(new_price, new_sale_price, new_cost_price)

        # Создаем обновленную доменную сущность
        updated_product = Product(
            id=existing_product.id,
            name=dto.name if dto.name is not None else existing_product.name,
            slug=dto.slug if dto.slug is not None else existing_product.slug,
            sku=dto.sku if dto.sku is not None else existing_product.sku,
            barcode=dto.barcode if dto.barcode is not None else existing_product.barcode,
            category_id=CategoryId(dto.category_id) if dto.category_id is not None else existing_product.category_id,
            brand_id=BrandId(dto.brand_id) if dto.brand_id is not None else existing_product.brand_id,
            description=dto.description if dto.description is not None else existing_product.description,
            price=Money(new_price),
            sale_price=Money(new_sale_price) if new_sale_price is not None else None,
            cost_price=Money(new_cost_price) if new_cost_price is not None else None,
            stock=dto.stock if dto.stock is not None else existing_product.stock,
            attributes=dto.attributes if dto.attributes is not None else existing_product.attributes,
            is_active=dto.is_active if dto.is_active is not None else existing_product.is_active
        )

        # Сохраняем через репозиторий
        return self.product_repo.update(updated_product)

    def _validate_prices(self, price, sale_price=None, cost_price=None):
        """Валидирует цены продукта"""
        if price <= 0:
            raise InvalidPriceError("Цена должна быть больше 0")
        
        if sale_price is not None:
            if sale_price <= 0:
                raise InvalidPriceError("Цена со скидкой должна быть больше 0")
            if sale_price >= price:
                raise InvalidPriceError("Цена со скидкой должна быть меньше обычной цены")
        
        if cost_price is not None:
            if cost_price < 0:
                raise InvalidPriceError("Себестоимость не может быть отрицательной")
            if cost_price >= price:
                raise InvalidPriceError("Себестоимость должна быть меньше цены продажи")

    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        """Обновление остатков продукта"""
        # Валидируем входные данные
        serializer = ProductStockUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Вызываем сервис
            result = self.update_stock_service.execute(
                product_id=pk,
                quantity_delta=serializer.validated_data['quantity_delta'],
                allow_negative=serializer.validated_data.get('allow_negative', False)
            )
            
            # Сериализуем результат
            response_serializer = ProductDetailSerializer(result)
            return Response(response_serializer.data)
            
        except InsufficientStockError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def update_price(self, request, pk=None):
        """Обновление цены продукта"""
        serializer = ProductUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Вызываем сервис обновления цены
            result = self.update_price_service.execute(
                product_id=int(pk),
                price=serializer.validated_data.get('price'),
                sale_price=serializer.validated_data.get('sale_price'),
                cost_price=serializer.validated_data.get('cost_price')
            )
            
            # Сериализуем результат
            response_serializer = ProductDetailSerializer(result)
            return Response(response_serializer.data)
            
        except PriceInvalidPriceError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except PriceProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Деактивация продукта"""
        try:
            # Вызываем сервис
            result = self.deactivate_product_service.execute(
                product_id=int(pk),
                force=request.data.get('force', False),
                reason=request.data.get('reason')
            )
            
            # Сериализуем результат
            response_serializer = ProductDetailSerializer(result)
            return Response(response_serializer.data)
            
        except DeactivateProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ProductHasActiveReferencesError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def bulk_update_prices(self, request):
        """Массовое обновление цен продуктов"""
        serializer = BulkUpdatePricesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.bulk_update_service.bulk_update_prices(
                updates=serializer.validated_data['updates'],
                fail_fast=serializer.validated_data.get('fail_fast', False)
            )
            
            response_serializer = BulkResultSerializer(result.to_dict())
            return Response(response_serializer.data)
            
        except BulkOperationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def bulk_update_categories(self, request):
        """Массовое изменение категорий продуктов"""
        serializer = BulkUpdateCategoriesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.bulk_update_service.bulk_update_categories(
                updates=serializer.validated_data['updates'],
                fail_fast=serializer.validated_data.get('fail_fast', False)
            )
            
            response_serializer = BulkResultSerializer(result.to_dict())
            return Response(response_serializer.data)
            
        except BulkOperationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def bulk_update_stock(self, request):
        """Массовое обновление остатков продуктов"""
        serializer = BulkUpdateStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.bulk_update_service.bulk_update_stock(
                updates=serializer.validated_data['updates'],
                fail_fast=serializer.validated_data.get('fail_fast', False)
            )
            
            response_serializer = BulkResultSerializer(result.to_dict())
            return Response(response_serializer.data)
            
        except BulkOperationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def bulk_deactivate(self, request):
        """Массовая деактивация продуктов"""
        serializer = BulkDeactivateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.bulk_update_service.bulk_deactivate(
                product_ids=serializer.validated_data['product_ids'],
                force=serializer.validated_data.get('force', False),
                reason=serializer.validated_data.get('reason')
            )
            
            response_serializer = BulkResultSerializer(result.to_dict())
            return Response(response_serializer.data)
            
        except BulkOperationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def inventory_report(self, request):
        """Получение отчета по инвентаризации"""
        filter_serializer = InventoryReportSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        try:
            report = self.inventory_service.generate_inventory_report(
                category_id=filter_serializer.validated_data.get('category_id'),
                include_inactive=filter_serializer.validated_data.get('include_inactive', False),
                low_stock_threshold=filter_serializer.validated_data.get('low_stock_threshold', 10),
                overstock_threshold=filter_serializer.validated_data.get('overstock_threshold', 1000)
            )
            
            # Сериализуем элементы отчета
            items_serializer = InventoryItemSerializer(report['items'], many=True)
            summary_serializer = InventorySummarySerializer(report['summary'])
            
            return Response({
                'summary': summary_serializer.data,
                'items': items_serializer.data,
                'generated_at': report['generated_at'],
                'parameters': report['parameters']
            })
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Получение товаров с низкими остатками"""
        threshold = int(request.query_params.get('threshold', 10))
        category_id = request.query_params.get('category_id')

        try:
            products = self.inventory_service.get_low_stock_products(
                threshold=threshold,
                category_id=int(category_id) if category_id else None
            )
            
            response_serializer = ProductListSerializer(products, many=True)
            return Response(response_serializer.data)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def out_of_stock(self, request):
        """Получение товаров без остатков"""
        category_id = request.query_params.get('category_id')

        try:
            products = self.inventory_service.get_out_of_stock_products(
                category_id=int(category_id) if category_id else None
            )
            
            response_serializer = ProductListSerializer(products, many=True)
            return Response(response_serializer.data)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def overstock(self, request):
        """Получение товаров с избыточными остатками"""
        threshold = int(request.query_params.get('threshold', 1000))
        category_id = request.query_params.get('category_id')

        try:
            products = self.inventory_service.get_overstock_products(
                threshold=threshold,
                category_id=int(category_id) if category_id else None
            )
            
            response_serializer = ProductListSerializer(products, many=True)
            return Response(response_serializer.data)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class ProductImageViewSet(ViewSet):
    """ViewSet для работы с изображениями продуктов"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Инициализируем сервисы
        product_repo = DjangoProductRepository()
        self.image_service = ManageProductImagesService(product_repo)

    def create(self, request):
        """Добавление изображения к продукту"""
        serializer = ProductImageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Получаем product_id из URL или данных
        product_id = request.data.get('product_id') or request.query_params.get('product_id')
        if not product_id:
            return Response(
                {"error": "Необходимо указать product_id"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = self.image_service.add_image(
                product_id=int(product_id),
                image_file=serializer.validated_data['image'],
                alt_text=serializer.validated_data.get('alt_text', ''),
                position=serializer.validated_data.get('position'),
                is_primary=serializer.validated_data.get('is_primary', False)
            )
            
            response_serializer = ProductImageSerializer(result)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )
            
        except ImageProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ImageValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def list(self, request):
        """Получение списка изображений продукта"""
        product_id = request.query_params.get('product_id')
        if not product_id:
            return Response(
                {"error": "Необходимо указать product_id"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            images = self.image_service.get_product_images(int(product_id))
            response_serializer = ProductImageSerializer(images, many=True)
            return Response(response_serializer.data)
            
        except ImageProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    def update(self, request, pk=None):
        """Обновление метаданных изображения"""
        serializer = ProductImageUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = self.image_service.update_image(
                image_id=int(pk),
                alt_text=serializer.validated_data.get('alt_text'),
                position=serializer.validated_data.get('position'),
                is_primary=serializer.validated_data.get('is_primary')
            )
            
            response_serializer = ProductImageSerializer(result)
            return Response(response_serializer.data)
            
        except ImageNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ImageValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def destroy(self, request, pk=None):
        """Удаление изображения"""
        try:
            self.image_service.delete_image(int(pk))
            return Response(status=status.HTTP_204_NO_CONTENT)
            
        except ImageNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['post'])
    def set_primary(self, request):
        """Установка главного изображения"""
        serializer = ProductImageSetPrimarySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = request.data.get('product_id')
        if not product_id:
            return Response(
                {"error": "Необходимо указать product_id"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = self.image_service.set_primary_image(
                product_id=int(product_id),
                image_id=serializer.validated_data['image_id']
            )
            
            response_serializer = ProductImageSerializer(result)
            return Response(response_serializer.data)
            
        except ImageProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ImageNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['post'])
    def reorder(self, request):
        """Переупорядочивание изображений продукта"""
        serializer = ProductImageReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = request.data.get('product_id')
        if not product_id:
            return Response(
                {"error": "Необходимо указать product_id"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = self.image_service.reorder_images(
                product_id=int(product_id),
                ordered_image_ids=serializer.validated_data['ordered_image_ids']
            )
            
            response_serializer = ProductImageSerializer(result, many=True)
            return Response(response_serializer.data)
            
        except ImageProductNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ImageNotFoundError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
