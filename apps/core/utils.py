"""Утилиты для работы с Pydantic валидацией в DRF views."""
from typing import Any, Dict, Type, TypeVar
from pydantic import BaseModel, ValidationError
from rest_framework.response import Response
from rest_framework import status

T = TypeVar('T', bound=BaseModel)


def extract_user_context(request) -> Dict[str, Any]:
    """Извлекает пользовательский контекст из запроса.
    
    Параметры
    ----------
    request : HttpRequest
        Django request объект
        
    Возвращает
    ----------
    Dict[str, Any]
        Словарь с пользовательским контекстом
    """
    context = {}
    
    # Добавляем user_id если пользователь аутентифицирован
    if hasattr(request, 'user') and request.user.is_authenticated:
        context['user_id'] = request.user.id
    
    # Добавляем session_key
    if hasattr(request, 'session') and request.session.session_key:
        context['session_key'] = request.session.session_key
        
    return context


def validate_pydantic_data(data: Dict[str, Any], dto_class: Type[T], context: Dict[str, Any] = None) -> T:
    """Валидирует данные через Pydantic DTO.
    
    Параметры
    ----------
    data : Dict[str, Any]
        Данные для валидации
    dto_class : Type[T]
        Pydantic модель для валидации
    context : Dict[str, Any], optional
        Дополнительный контекст
        
    Возвращает
    ----------
    T
        Валидированный DTO объект
        
    Вызывает исключения
    -------------------
    ValidationError
        При ошибках валидации
    """
    if context:
        data.update(context)
    
    return dto_class(**data)


def handle_validation_error(error: ValidationError) -> Response:
    """Обрабатывает Pydantic ValidationError для DRF ответа.
    
    Параметры
    ----------
    error : ValidationError
        Pydantic ошибка валидации
        
    Возвращает
    ----------
    Response
        DRF Response с деталями ошибки
    """
    error_details = {}
    
    for validation_error in error.errors():
        field_name = '.'.join(str(loc) for loc in validation_error['loc'])
        error_details[field_name] = validation_error['msg']
    
    return Response({
        "error": "Ошибки валидации",
        "details": error_details
    }, status=status.HTTP_400_BAD_REQUEST)
