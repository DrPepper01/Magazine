from django.core.exceptions import ValidationError
from django.db.models import Count


def validate_max_images_per_product(product_id, max_images=10):
    """
    Валидатор для ограничения количества изображений на продукт
    """
    from .models import ProductImage
    
    current_count = ProductImage.objects.filter(product_id=product_id).count()
    if current_count >= max_images:
        raise ValidationError(
            f"Превышено максимальное количество изображений для продукта. "
            f"Максимум: {max_images}, текущее количество: {current_count}"
        )


def validate_image_file_size(image, max_size_mb=5):
    """
    Валидатор размера файла изображения
    """
    if image.size > max_size_mb * 1024 * 1024:
        raise ValidationError(
            f"Размер файла не должен превышать {max_size_mb}MB. "
            f"Текущий размер: {image.size / (1024 * 1024):.1f}MB"
        )


def validate_only_one_primary_image(product_id, exclude_image_id=None):
    """
    Валидатор для проверки что у продукта только одно главное изображение
    """
    from .models import ProductImage
    
    queryset = ProductImage.objects.filter(
        product_id=product_id, 
        is_primary=True
    )
    
    if exclude_image_id:
        queryset = queryset.exclude(id=exclude_image_id)
    
    if queryset.exists():
        raise ValidationError(
            "У продукта может быть только одно главное изображение"
        ) 