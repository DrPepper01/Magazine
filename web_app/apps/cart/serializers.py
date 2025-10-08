# Этот файл больше не нужен - используем Pydantic DTOs напрямую
# 
# Ранее здесь были DRF serializers, но они создавали избыточный слой:
# Pydantic DTO -> DRF Serializer -> JSON Response
#
# Теперь используется прямой путь:
# Pydantic DTO -> model_dump() -> JSON Response
#
# Это более эффективно и избавляет от дублирования логики сериализации.
