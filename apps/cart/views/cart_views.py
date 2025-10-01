from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from pydantic import ValidationError

from apps.cart.dtos import (
    AddItemInDTO,
    UpdateItemInDTO,
    RemoveItemInDTO,
    GetCartInDTO,
)
from apps.cart.services import (
    add_item_to_cart,
    update_item_qty,
    remove_item_from_cart,
    get_cart,
)
from apps.cart.serializers import CartOutSerializer  # Оставляем только output serializer
from apps.cart.exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError,
    CartBusinessError,
)
from apps.core.utils import extract_user_context, validate_pydantic_data, handle_validation_error
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from pydantic import ValidationError

__all__ = ["CartDetailView", "CartItemView"]


class CartDetailView(APIView):
    """Endpoint для получения данных корзины.

    Подробнее
    ---------
    Возвращает DTO корзины в унифицированном формате. Если клиент
    передаёт `cart_id`, берётся существующая корзина, иначе создаётся/
    извлекается корзина по связке (`user_id`, `session_key`).

    Авторизация не обязательна – для анонимов корзина
    идентифицируется по `session_key` в cookies.
    """

    permission_classes = [AllowAny]

    @extend_schema(
        tags=['cart'],
        summary='Получить корзину пользователя',
        description='Возвращает содержимое корзины текущего пользователя.',
        parameters=[
            OpenApiParameter(
                name='cart_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description='Явный идентификатор корзины (опционально)'
            )
        ],
        responses={
            200: OpenApiResponse(
                description='Корзина успешно получена'
            )
        }
    )
    def get(self, request):
        """Получить корзину.

        Параметры запроса
        -----------------
        cart_id : int, optional
            Явный идентификатор корзины.

        Возвращает
        -----------
        Response
            JSON-представление `CartDTO`.
        """
        try:
            # Объединяем query_params с пользовательским контекстом
            data = dict(request.query_params)
            context = extract_user_context(request)
            
            # Валидируем с помощью Pydantic
            dto = validate_pydantic_data(data, GetCartInDTO, context)
            
            # Выполняем бизнес-логику
            cart_dto = get_cart.handle(dto)
            
            # Возвращаем ответ через DRF output serializer
            response_serializer = CartOutSerializer(cart_dto)
            return Response(response_serializer.data)
            
        except ValidationError as e:
            return handle_validation_error(e)


class CartItemView(APIView):
    """
    Управление позициями в корзине.
    
    Операции изменения корзины (POST, PATCH, DELETE) требуют JWT аутентификации.
    """
    
    def get_permissions(self):
        """
        Требуем аутентификацию для всех операций изменения корзины.
        """
        if self.request.method in ['POST', 'PATCH', 'DELETE']:
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [AllowAny]
        
        return [permission() for permission in permission_classes]

    # ─── Add Item ──────────────────────────────────────────────────────────────

    @extend_schema(
        tags=['cart'],
        summary='Добавить товар в корзину',
        description='Добавляет товар в корзину пользователя. Требует аутентификации.',
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'cart_id': {'type': 'integer', 'nullable': True, 'description': 'ID корзины (опционально)'},
                    'product_id': {'type': 'integer', 'description': 'ID товара'},
                    'quantity': {'type': 'integer', 'minimum': 1, 'description': 'Количество товара'}
                },
                'required': ['product_id', 'quantity']
            }
        },
        responses={
            201: OpenApiResponse(description='Товар успешно добавлен в корзину'),
            400: OpenApiResponse(description='Ошибки валидации или недоступность товара'),
            401: OpenApiResponse(description='Требуется аутентификация'),
            404: OpenApiResponse(description='Товар не найден')
        }
    )
    def post(self, request):
        """Добавить товар в корзину.

        Тело запроса (JSON)
        -------------------
        cart_id : int | null
            Идентификатор корзины (если уже создана).
        product_id : int
            ID товара каталога.
        quantity : int
            Количество единиц товара.

        Возможные коды ответа
        ---------------------
        201 Created – позиция успешно добавлена;
        400 Bad Request – бизнес-ошибка (макс. количество, нет на складе и т.д.);
        404 Not Found – товар не найден.
        """
        try:
            # Объединяем request.data с пользовательским контекстом
            data = dict(request.data)
            context = extract_user_context(request)
            
            # Валидируем с помощью Pydantic
            dto = validate_pydantic_data(data, AddItemInDTO, context)
            
            # Выполняем бизнес-логику
            cart = add_item_to_cart.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return handle_validation_error(e)
        except ProductNotFoundError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except (ProductNotAvailableError, InsufficientStockError) as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except MaxItemQuantityError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except CartBusinessError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # ─── Update Quantity ───────────────────────────────────────────────────────

    @extend_schema(
        tags=['cart'],
        summary='Обновить количество товара в корзине',
        description='Изменяет количество товара в корзине пользователя. Требует аутентификации.',
        parameters=[
            OpenApiParameter(
                name='product_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
                description='Идентификатор товара в корзине'
            )
        ],
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'cart_id': {'type': 'integer', 'description': 'ID корзины'},
                    'quantity': {'type': 'integer', 'minimum': 1, 'description': 'Новое количество'}
                },
                'required': ['cart_id', 'quantity']
            }
        },
        responses={
            200: OpenApiResponse(description='Количество товара успешно обновлено'),
            400: OpenApiResponse(description='Ошибки валидации'),
            401: OpenApiResponse(description='Требуется аутентификация')
        }
    )
    def patch(self, request, product_id: int):
        """Изменить количество позиции.

        URL-параметры
        --------------
        product_id : int
            Идентификатор товара в корзине.

        Тело запроса
        ------------
        cart_id : int
            ID корзины.
        quantity : int
            Новое количество.
        """
        try:
            # Объединяем request.data с product_id из URL
            data = dict(request.data)
            data['product_id'] = product_id
            
            # Валидируем с помощью Pydantic
            dto = validate_pydantic_data(data, UpdateItemInDTO)
            
            # Выполняем бизнес-логику
            cart = update_item_qty.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data)

        except ValidationError as e:
            return handle_validation_error(e)
        except CartBusinessError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # ─── Remove Item ───────────────────────────────────────────────────────────

    @extend_schema(
        tags=['cart'],
        summary='Удалить товар из корзины',
        description='Удаляет товар из корзины пользователя. Требует аутентификации.',
        parameters=[
            OpenApiParameter(
                name='product_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
                description='Товар, который нужно удалить'
            ),
            OpenApiParameter(
                name='cart_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description='ID корзины'
            )
        ],
        responses={
            204: OpenApiResponse(description='Товар успешно удален из корзины'),
            400: OpenApiResponse(description='Ошибки валидации'),
            401: OpenApiResponse(description='Требуется аутентификация')
        }
    )
    def delete(self, request, product_id: int):
        """Удалить позицию из корзины.

        URL-параметры
        --------------
        product_id : int
            Товар, который нужно удалить.

        Query-параметры
        ----------------
        cart_id : int
            ID корзины.
        """
        try:
            # Объединяем query_params с product_id из URL
            data = dict(request.query_params)
            data['product_id'] = product_id
            
            # Валидируем с помощью Pydantic
            dto = validate_pydantic_data(data, RemoveItemInDTO)
            
            # Выполняем бизнес-логику
            cart = remove_item_from_cart.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data, status=status.HTTP_204_NO_CONTENT)

        except ValidationError as e:
            return handle_validation_error(e)
        except CartBusinessError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST) 