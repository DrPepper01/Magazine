from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status

from web_app.apps.cart.dtos import (
    AddItemInDTO,
    UpdateItemInDTO,
    RemoveItemInDTO,
    GetCartInDTO,
)
from web_app.apps.cart.services import (
    add_item_to_cart,
    update_item_qty,
    remove_item_from_cart,
    get_cart,
)
from web_app.apps.cart.serializers import (
    CartOutSerializer,
    AddItemInSerializer,
    UpdateItemInSerializer,
    GetCartInSerializer,
)
from web_app.apps.cart.exceptions import (
    ProductNotFoundError,
    ProductNotAvailableError,
    InsufficientStockError,
    MaxItemQuantityError,
    CartBusinessError,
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
        serializer = GetCartInSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        dto = GetCartInDTO(
            cart_id=serializer.validated_data.get("cart_id"),
            user_id=request.user.id if request.user.is_authenticated else None,
            session_key=request.session.session_key,
        )
        cart_dto = get_cart.handle(dto)
        response_serializer = CartOutSerializer(cart_dto)
        return Response(response_serializer.data)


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
        serializer = AddItemInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dto = AddItemInDTO(
                cart_id=serializer.validated_data.get("cart_id"),
                product_id=serializer.validated_data["product_id"],
                quantity=serializer.validated_data["quantity"],
                user_id=request.user.id if request.user.is_authenticated else None,
                session_key=request.session.session_key,
            )
            cart = add_item_to_cart.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)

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
        serializer = UpdateItemInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dto = UpdateItemInDTO(
                cart_id=serializer.validated_data.get("cart_id"),
                product_id=product_id,
                quantity=serializer.validated_data["quantity"],
            )
            cart = update_item_qty.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data)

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
        serializer = GetCartInSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        try:
            dto = RemoveItemInDTO(
                cart_id=serializer.validated_data.get("cart_id"),
                product_id=product_id,
            )
            cart = remove_item_from_cart.handle(dto)
            response_serializer = CartOutSerializer(cart)
            return Response(response_serializer.data, status=status.HTTP_204_NO_CONTENT)

        except CartBusinessError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST) 