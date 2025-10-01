from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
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
from apps.cart.utils.pydantic_validation import (
    validate_pydantic_data,
    handle_validation_error,
    extract_user_context,
)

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
    permission_classes = [AllowAny]

    # ─── Add Item ──────────────────────────────────────────────────────────────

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