"""Утилиты для работы с Pydantic валидацией в DRF views."""

from typing import Dict, Any, Type, TypeVar
from pydantic import BaseModel, ValidationError
from rest_framework.response import Response
from rest_framework import status

T = TypeVar('T', bound=BaseModel)


def validate_pydantic_data(
    data: Dict[str, Any], 
    model_class: Type[T], 
    context: Dict[str, Any] = None
) -> T:
    """Валидировать данные с помощью Pydantic модели.
    
    Параметры
    ---------
    data : Dict[str, Any]
        Данные для валидации.
    model_class : Type[T]
        Pydantic модель для валидации.
    context : Dict[str, Any], optional
        Дополнительный контекст (например, request, user).
        
    Возвращает
    ----------
    T
        Валидированный экземпляр Pydantic модели.
        
    Исключения
    ----------
    ValidationError
        При ошибке валидации данных.
    """
    # Добавляем контекст в данные если он есть
    if context:
        data = {**data, **context}
    
    return model_class(**data)


def handle_validation_error(validation_error: ValidationError) -> Response:
    """Обработать Pydantic ValidationError и вернуть DRF Response.
    
    Параметры
    ---------
    validation_error : ValidationError
        Ошибка валидации от Pydantic.
        
    Возвращает
    ----------
    Response
        DRF Response с детализированными ошибками валидации.
    """
    errors = {}
    
    for error in validation_error.errors():
        field_path = '.'.join(str(loc) for loc in error['loc'])
        field_name = error['loc'][-1] if error['loc'] else 'root'
        
        # Формируем удобочитаемое сообщение об ошибке
        message = error['msg']
        
        # Добавляем контекст если есть
        if error.get('ctx'):
            ctx = error['ctx']
            if 'limit_value' in ctx:
                message = f"{message} (максимум: {ctx['limit_value']})"
            elif 'given' in ctx and 'permitted' in ctx:
                message = f"{message} (получено: {ctx['given']}, ожидается: {', '.join(map(str, ctx['permitted']))})"
        
        # Группируем ошибки по полям
        if field_name not in errors:
            errors[field_name] = []
        errors[field_name].append(message)
    
    return Response(
        {
            'error': 'Validation failed',
            'details': errors
        },
        status=status.HTTP_400_BAD_REQUEST
    )


def extract_user_context(request) -> Dict[str, Any]:
    """Извлечь пользовательский контекст из request.
    
    Параметры
    ---------
    request : HttpRequest
        Django/DRF request объект.
        
    Возвращает
    ----------
    Dict[str, Any]
        Словарь с пользовательским контекстом.
    """
    context = {}
    
    # Добавляем user_id если пользователь аутентифицирован
    if hasattr(request, 'user') and request.user.is_authenticated:
        context['user_id'] = request.user.id
    
    # Добавляем session_key для анонимных пользователей
    if hasattr(request, 'session'):
        context['session_key'] = request.session.session_key
    
    return context
