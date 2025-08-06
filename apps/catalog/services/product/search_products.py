from typing import Optional
from ...interfaces import IProductRepository
from ...dtos.filter_dtos import ProductFilterInDTO, PaginatedProductListOutDTO
from ...dtos.product_dtos import ProductListOutDTO


class SearchProductsService:
    """Use-case: Поиск и фильтрация продуктов"""

    def __init__(self, product_repo: IProductRepository):
        self._repo = product_repo

    def execute(self, filter_dto: ProductFilterInDTO) -> PaginatedProductListOutDTO:
        """
        Ищет и фильтрует продукты по заданным критериям
        
        Args:
            filter_dto: Критерии фильтрации и параметры пагинации
        """
        # Получаем отфильтрованные продукты и общее количество
        products, total_items = self._repo.filter(filter_dto)

        # Вычисляем общее количество страниц
        total_pages = (total_items + filter_dto.per_page - 1) // filter_dto.per_page

        # Преобразуем продукты в DTO
        items = [
            ProductListOutDTO(
                id=p.id.value,
                name=p.name,
                slug=p.slug,
                sku=p.sku,
                price=p.price.amount,
                sale_price=p.sale_price.amount if p.sale_price else None,
                stock=p.stock,
                is_active=p.is_active,
                primary_image=p.get_primary_image(),
                category_name=p.category.name,
                brand_name=p.brand.name if p.brand else None
            )
            for p in products
        ]

        # Возвращаем пагинированный результат
        return PaginatedProductListOutDTO(
            items=items,
            total_items=total_items,
            page=filter_dto.page,
            per_page=filter_dto.per_page,
            total_pages=total_pages
        ) 