from typing import List, Optional
from django.core.files.uploadedfile import UploadedFile
from ...domain.entities import Product, ProductId
from ...interfaces import IProductRepository
from ...models import ProductImage as DjangoProductImage
from ...validators import validate_max_images_per_product, validate_image_file_size, validate_only_one_primary_image


class ProductNotFoundError(Exception):
    """Продукт не найден"""
    pass


class ImageNotFoundError(Exception):
    """Изображение не найдено"""
    pass


class ImageValidationError(Exception):
    """Ошибка валидации изображения"""
    pass


class ManageProductImagesService:
    """Use-case: Управление изображениями продукта"""

    def __init__(self, product_repo: IProductRepository):
        self._repo = product_repo

    def add_image(
        self,
        product_id: int,
        image_file: UploadedFile,
        alt_text: str = "",
        position: Optional[int] = None,
        is_primary: bool = False
    ) -> dict:
        """
        Добавляет изображение к продукту
        
        Args:
            product_id: ID продукта
            image_file: Файл изображения
            alt_text: Альтернативный текст
            position: Позиция в списке (None = в конец)
            is_primary: Является ли главным изображением
            
        Raises:
            ProductNotFoundError: Если продукт не найден
            ImageValidationError: Если изображение не прошло валидацию
        """
        # Проверяем существование продукта
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        try:
            # Валидируем количество изображений
            validate_max_images_per_product(product_id)
            
            # Валидируем размер файла
            validate_image_file_size(image_file)
            
            # Валидируем единственность главного изображения
            if is_primary:
                validate_only_one_primary_image(product_id)
            
        except Exception as e:
            raise ImageValidationError(str(e))

        # Определяем позицию если не указана
        if position is None:
            last_image = DjangoProductImage.objects.filter(product_id=product_id).order_by('-position').first()
            position = (last_image.position + 1) if last_image else 0

        # Создаем изображение
        image = DjangoProductImage.objects.create(
            product_id=product_id,
            image=image_file,
            alt_text=alt_text,
            position=position,
            is_primary=is_primary
        )

        return {
            'id': image.id,
            'product_id': image.product_id,
            'url': image.image.url,
            'alt_text': image.alt_text,
            'position': image.position,
            'is_primary': image.is_primary
        }

    def update_image(
        self,
        image_id: int,
        alt_text: Optional[str] = None,
        position: Optional[int] = None,
        is_primary: Optional[bool] = None
    ) -> dict:
        """
        Обновляет метаданные изображения
        """
        try:
            image = DjangoProductImage.objects.get(id=image_id)
        except DjangoProductImage.DoesNotExist:
            raise ImageNotFoundError(f"Изображение с ID {image_id} не найдено")

        # Валидируем единственность главного изображения
        if is_primary is True and not image.is_primary:
            try:
                validate_only_one_primary_image(image.product_id, exclude_image_id=image_id)
            except Exception as e:
                raise ImageValidationError(str(e))

        # Обновляем поля
        if alt_text is not None:
            image.alt_text = alt_text
        if position is not None:
            image.position = position
        if is_primary is not None:
            image.is_primary = is_primary

        image.save()

        return {
            'id': image.id,
            'product_id': image.product_id,
            'url': image.image.url,
            'alt_text': image.alt_text,
            'position': image.position,
            'is_primary': image.is_primary
        }

    def delete_image(self, image_id: int) -> None:
        """
        Удаляет изображение
        """
        try:
            image = DjangoProductImage.objects.get(id=image_id)
        except DjangoProductImage.DoesNotExist:
            raise ImageNotFoundError(f"Изображение с ID {image_id} не найдено")

        # Удаляем файл и запись
        image.delete()

    def set_primary_image(self, product_id: int, image_id: int) -> dict:
        """
        Устанавливает главное изображение продукта
        """
        # Проверяем существование продукта
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        try:
            image = DjangoProductImage.objects.get(id=image_id, product_id=product_id)
        except DjangoProductImage.DoesNotExist:
            raise ImageNotFoundError(f"Изображение с ID {image_id} не найдено для продукта {product_id}")

        # Сбрасываем primary у всех изображений продукта
        DjangoProductImage.objects.filter(product_id=product_id).update(is_primary=False)
        
        # Устанавливаем новое главное изображение
        image.is_primary = True
        image.save()

        return {
            'id': image.id,
            'product_id': image.product_id,
            'url': image.image.url,
            'alt_text': image.alt_text,
            'position': image.position,
            'is_primary': image.is_primary
        }

    def reorder_images(self, product_id: int, ordered_image_ids: List[int]) -> List[dict]:
        """
        Переупорядочивает изображения продукта
        
        Args:
            product_id: ID продукта
            ordered_image_ids: Список ID изображений в нужном порядке
        """
        # Проверяем существование продукта
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        # Получаем все изображения продукта
        images = DjangoProductImage.objects.filter(product_id=product_id)
        existing_ids = set(images.values_list('id', flat=True))

        # Проверяем что все ID принадлежат этому продукту
        for img_id in ordered_image_ids:
            if img_id not in existing_ids:
                raise ImageNotFoundError(f"Изображение {img_id} не принадлежит продукту {product_id}")

        # Обновляем позиции
        updated_images = []
        for position, image_id in enumerate(ordered_image_ids):
            image = DjangoProductImage.objects.get(id=image_id)
            image.position = position
            image.save()
            
            updated_images.append({
                'id': image.id,
                'product_id': image.product_id,
                'url': image.image.url,
                'alt_text': image.alt_text,
                'position': image.position,
                'is_primary': image.is_primary
            })

        return updated_images

    def get_product_images(self, product_id: int) -> List[dict]:
        """
        Получает все изображения продукта
        """
        # Проверяем существование продукта
        product = self._repo.get_by_id(ProductId(product_id))
        if not product:
            raise ProductNotFoundError(f"Продукт с ID {product_id} не найден")

        images = DjangoProductImage.objects.filter(product_id=product_id).order_by('position')
        
        return [
            {
                'id': image.id,
                'product_id': image.product_id,
                'url': image.image.url,
                'alt_text': image.alt_text,
                'position': image.position,
                'is_primary': image.is_primary
            }
            for image in images
        ] 