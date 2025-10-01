"""
Views для модуля orders.
Все эндпоинты требуют аутентификации через JWT.
"""
from rest_framework import permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.orders.services.list_user_orders import ListUserOrdersService
from apps.orders.services.get_order import GetOrderService
from apps.orders.services.create_order import CreateOrderService
from apps.orders.services.update_order_status import UpdateOrderStatusService
from apps.users.models import CustomUser
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

__all__ = ["OrderListView", "OrderDetailView", "OrderCreateView", "OrderStatusUpdateView"]


class OrderListView(APIView):
    """
    Список заказов текущего пользователя.
    
    GET /api/orders/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        tags=['orders'],
        summary='Получить список заказов',
        description='Возвращает список всех заказов текущего аутентифицированного пользователя с пагинацией.',
        parameters=[
            OpenApiParameter(
                name='page',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description='Номер страницы (по умолчанию 1)'
            ),
            OpenApiParameter(
                name='per_page',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description='Количество заказов на странице (по умолчанию 20, максимум 100)'
            )
        ],
        responses={
            200: OpenApiResponse(
                description='Список заказов успешно получен',
                response={
                    'type': 'object',
                    'properties': {
                        'orders': {
                            'type': 'array',
                            'items': {
                                'type': 'object',
                                'properties': {
                                    'id': {'type': 'integer'},
                                    'order_number': {'type': 'string'},
                                    'status': {'type': 'string'},
                                    'total_amount': {'type': 'number'},
                                    'currency': {'type': 'string'},
                                    'items_count': {'type': 'integer'},
                                    'created_at': {'type': 'string', 'format': 'date-time'}
                                }
                            }
                        },
                        'total_count': {'type': 'integer'},
                        'page': {'type': 'integer'},
                        'per_page': {'type': 'integer'},
                        'total_pages': {'type': 'integer'}
                    }
                }
            ),
            401: OpenApiResponse(description='Требуется аутентификация')
        }
    )

    def get(self, request):
        try:
            service = ListUserOrdersService()
            result = service.execute(user_id=request.user.id)
            
            return Response({
                "orders": [order.dict() for order in result.orders],
                "total_count": result.total_count,
                "page": result.page,
                "per_page": result.per_page,
                "total_pages": result.total_pages
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {"error": "Ошибка получения списка заказов"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrderDetailView(APIView):
    """
    Детали конкретного заказа.
    
    GET /api/orders/{order_id}/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        tags=['orders'],
        summary='Получить детали заказа',
        description='Возвращает подробную информацию о конкретном заказе пользователя.',
        parameters=[
            OpenApiParameter(
                name='order_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
                description='ID заказа'
            )
        ],
        responses={
            200: OpenApiResponse(
                description='Детали заказа',
                response={
                    'type': 'object',
                    'properties': {
                        'id': {'type': 'integer'},
                        'order_number': {'type': 'string'},
                        'status': {'type': 'string'},
                        'total_amount': {'type': 'number'},
                        'currency': {'type': 'string'},
                        'items': {
                            'type': 'array',
                            'items': {
                                'type': 'object',
                                'properties': {
                                    'product_name': {'type': 'string'},
                                    'quantity': {'type': 'integer'},
                                    'price': {'type': 'number'}
                                }
                            }
                        },
                        'created_at': {'type': 'string', 'format': 'date-time'},
                        'updated_at': {'type': 'string', 'format': 'date-time'}
                    }
                }
            ),
            404: OpenApiResponse(description='Заказ не найден'),
            401: OpenApiResponse(description='Требуется аутентификация')
        }
    )

    def get(self, request, order_id):
        try:
            service = GetOrderService()
            order = service.execute(
                order_id=order_id,
                user_id=request.user.id
            )
            
            return Response(order.dict(), status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"error": "Ошибка получения заказа"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrderCreateView(APIView):
    """
    Создание нового заказа из корзины.
    
    POST /api/orders/create/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        tags=['orders'],
        summary='Создать новый заказ',
        description='Создает новый заказ на основе текущей корзины пользователя.',
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'delivery_address': {'type': 'string', 'description': 'Адрес доставки'},
                    'payment_method': {'type': 'string', 'description': 'Способ оплаты'},
                    'notes': {'type': 'string', 'description': 'Дополнительные комментарии'}
                },
                'required': ['delivery_address']
            }
        },
        responses={
            201: OpenApiResponse(
                description='Заказ успешно создан',
                response={
                    'type': 'object',
                    'properties': {
                        'id': {'type': 'integer'},
                        'order_number': {'type': 'string'},
                        'status': {'type': 'string'},
                        'total_amount': {'type': 'number'}
                    }
                }
            ),
            400: OpenApiResponse(description='Ошибки валидации или пустая корзина'),
            401: OpenApiResponse(description='Требуется аутентификация')
        },
        examples=[
            OpenApiExample(
                'Пример создания заказа',
                value={
                    'delivery_address': 'ул. Пушкина, д. 10, кв. 25',
                    'payment_method': 'card',
                    'notes': 'Оставить у двери'
                },
                request_only=True
            )
        ]
    )

    def post(self, request):
        try:
            service = CreateOrderService()
            order = service.execute(
                user_id=request.user.id,
                **request.data
            )
            
            return Response(
                order.dict(),
                status=status.HTTP_201_CREATED
            )
            
        except ValidationError as e:
            return Response(
                {"error": "Ошибка валидации", "details": e.errors()},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": "Ошибка создания заказа"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrderStatusUpdateView(APIView):
    """
    Обновление статуса заказа (только для админов/менеджеров).
    
    PATCH /api/orders/{order_id}/status/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        tags=['orders'],
        summary='Обновить статус заказа',
        description='Обновляет статус заказа. Доступно только администраторам.',
        parameters=[
            OpenApiParameter(
                name='order_id',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
                description='ID заказа'
            )
        ],
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'status': {
                        'type': 'string',
                        'enum': ['pending', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled'],
                        'description': 'Новый статус заказа'
                    }
                },
                'required': ['status']
            }
        },
        responses={
            200: OpenApiResponse(
                description='Статус заказа успешно обновлен',
                response={
                    'type': 'object',
                    'properties': {
                        'message': {'type': 'string'},
                        'new_status': {'type': 'string'}
                    }
                }
            ),
            403: OpenApiResponse(description='Недостаточно прав доступа'),
            404: OpenApiResponse(description='Заказ не найден'),
            401: OpenApiResponse(description='Требуется аутентификация')
        },
        examples=[
            OpenApiExample(
                'Пример обновления статуса',
                value={'status': 'confirmed'},
                request_only=True
            )
        ]
    )

    def patch(self, request, order_id):
        # Дополнительная проверка роли пользователя
        if not hasattr(request.user, 'role') or request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Недостаточно прав для выполнения действия"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            service = UpdateOrderStatusService()
            order = service.execute(
                order_id=order_id,
                new_status=request.data.get('status'),
                updated_by_user_id=request.user.id
            )
            
            return Response(
                order.dict(),
                status=status.HTTP_200_OK
            )
            
        except ValidationError as e:
            return Response(
                {"error": "Ошибка валидации", "details": e.errors()},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": "Ошибка обновления статуса заказа"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 