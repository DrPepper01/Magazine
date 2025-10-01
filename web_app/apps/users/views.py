"""
Views для модуля users.
Включает регистрацию пользователей и JWT аутентификацию.
"""

from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from pydantic import BaseModel, ValidationError, field_validator
from typing import Optional
import json
from typing import Any, Dict
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse
from drf_spectacular.openapi import AutoSchema

User = get_user_model()


class UserRegistrationDTO(BaseModel):
    """DTO для регистрации пользователя."""
    email: str
    password: str
    password_confirm: str
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    role: Optional[str] = User.Role.CUSTOMER

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if not v or '@' not in v:
            raise ValueError('Некорректный email адрес')
        return v.lower()

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Пароль должен содержать минимум 8 символов')
        return v

    def validate_passwords_match(self):
        """Проверка совпадения паролей."""
        if self.password != self.password_confirm:
            raise ValueError('Пароли не совпадают')


class RegisterView(APIView):
    """
    Регистрация нового пользователя.
    
    POST /api/users/register/
    """
    permission_classes = []  # Открытый доступ для регистрации
    
    @extend_schema(
        tags=['authentication'],
        summary='Регистрация пользователя',
        description='Создает новую учетную запись пользователя и возвращает JWT токены для немедленной аутентификации.',
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'email': {'type': 'string', 'format': 'email', 'description': 'Email адрес пользователя'},
                    'password': {'type': 'string', 'minLength': 8, 'description': 'Пароль (минимум 8 символов)'},
                    'password_confirm': {'type': 'string', 'description': 'Подтверждение пароля'},
                    'first_name': {'type': 'string', 'description': 'Имя пользователя'},
                    'last_name': {'type': 'string', 'description': 'Фамилия пользователя'},
                },
                'required': ['email', 'password', 'password_confirm', 'first_name', 'last_name']
            }
        },
        responses={
            201: OpenApiResponse(
                description='Пользователь успешно зарегистрирован',
                response={
                    'type': 'object',
                    'properties': {
                        'user': {
                            'type': 'object',
                            'properties': {
                                'id': {'type': 'integer'},
                                'email': {'type': 'string'},
                                'first_name': {'type': 'string'},
                                'last_name': {'type': 'string'},
                                'role': {'type': 'string'}
                            }
                        },
                        'access': {'type': 'string', 'description': 'JWT access token'},
                        'refresh': {'type': 'string', 'description': 'JWT refresh token'}
                    }
                }
            ),
            400: OpenApiResponse(
                description='Ошибки валидации',
                response={
                    'type': 'object',
                    'properties': {
                        'error': {'type': 'string'}
                    }
                }
            )
        },
        examples=[
            OpenApiExample(
                'Пример регистрации',
                value={
                    'email': 'user@example.com',
                    'password': 'securepassword123',
                    'password_confirm': 'securepassword123',
                    'first_name': 'Иван',
                    'last_name': 'Петров'
                },
                request_only=True
            )
        ]
    )
    def post(self, request):
        try:
            # Валидация через Pydantic
            user_data = UserRegistrationDTO(**request.data)
            user_data.validate_passwords_match()
            
            # Проверка существования пользователя
            if User.objects.filter(email=user_data.email).exists():
                return Response(
                    {"error": "Пользователь с таким email уже существует"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Создание пользователя
            # Используем email как username для упрощения
            username = user_data.email.split('@')[0]  # Берем часть до @
            user = User.objects.create_user(
                username=username,
                email=user_data.email,
                password=user_data.password,
                first_name=user_data.first_name,
                last_name=user_data.last_name,
                role=user_data.role
            )
            
            # Генерация JWT токенов
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            
            return Response({
                "message": "Пользователь успешно зарегистрирован",
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "role": user.role,
                },
                "tokens": {
                    "access": str(access_token),
                    "refresh": str(refresh),
                }
            }, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            # Обрабатываем ошибки валидации Pydantic
            error_details = []
            for error in e.errors():
                error_details.append({
                    "field": ".".join(str(x) for x in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"]
                })
            return Response(
                {"error": "Ошибка валидации", "details": error_details},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": "Внутренняя ошибка сервера"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
