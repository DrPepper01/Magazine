"""
Сервис отправки уведомлений для приложения notifications.
Содержит функции для отправки email и SMS уведомлений.
На данном этапе функции выводят логи в консоль.
"""
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class EmailMessage:
    """Структура email сообщения."""
    to_email: str
    subject: str
    message: str
    from_email: Optional[str] = None
    html_message: Optional[str] = None


@dataclass
class SMSMessage:
    """Структура SMS сообщения."""
    to_phone: str
    message: str


def send_email(
    to_email: str,
    subject: str,
    message: str,
    from_email: Optional[str] = None,
    html_message: Optional[str] = None,
    **kwargs
) -> bool:
    """
    Отправляет email уведомление.
    
    На данном этапе просто логирует сообщение в консоль.
    В будущем здесь будет интеграция с реальным email-провайдером.
    
    Args:
        to_email: Email получателя
        subject: Тема письма
        message: Текст сообщения
        from_email: Email отправителя (опционально)
        html_message: HTML версия сообщения (опционально)
        **kwargs: Дополнительные параметры
        
    Returns:
        bool: True если отправка успешна, False при ошибке
    """
    try:
        email_data = EmailMessage(
            to_email=to_email,
            subject=subject,
            message=message,
            from_email=from_email,
            html_message=html_message
        )
        
        # Логируем отправку email
        logger.info(
            f"📧 EMAIL SENT TO: {to_email}\n"
            f"   Subject: {subject}\n"
            f"   From: {from_email or 'noreply@calliope.com'}\n"
            f"   Message: {message[:100]}{'...' if len(message) > 100 else ''}"
        )
        
        # Имитируем успешную отправку
        print(f"📧 [EMAIL] TO: {to_email} | SUBJECT: {subject}")
        print(f"   MESSAGE: {message}")
        print("   ✅ Email sent successfully!")
        print("-" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        print(f"❌ [EMAIL ERROR] Failed to send to {to_email}: {str(e)}")
        return False


def send_sms(
    to_phone: str,
    message: str,
    **kwargs
) -> bool:
    """
    Отправляет SMS уведомление.
    
    На данном этапе просто логирует сообщение в консоль.
    В будущем здесь будет интеграция с SMS-провайдером.
    
    Args:
        to_phone: Номер телефона получателя
        message: Текст SMS сообщения
        **kwargs: Дополнительные параметры
        
    Returns:
        bool: True если отправка успешна, False при ошибке
    """
    try:
        sms_data = SMSMessage(
            to_phone=to_phone,
            message=message
        )
        
        # Логируем отправку SMS
        logger.info(
            f"📱 SMS SENT TO: {to_phone}\n"
            f"   Message: {message[:100]}{'...' if len(message) > 100 else ''}"
        )
        
        # Имитируем успешную отправку
        print(f"📱 [SMS] TO: {to_phone}")
        print(f"   MESSAGE: {message}")
        print("   ✅ SMS sent successfully!")
        print("-" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send SMS to {to_phone}: {str(e)}")
        print(f"❌ [SMS ERROR] Failed to send to {to_phone}: {str(e)}")
        return False


def send_push_notification(
    user_id: int,
    title: str,
    message: str,
    data: Optional[Dict[str, Any]] = None,
    **kwargs
) -> bool:
    """
    Отправляет push уведомление.
    
    На данном этапе просто логирует сообщение в консоль.
    В будущем здесь будет интеграция с push-сервисом (FCM, APNS).
    
    Args:
        user_id: ID пользователя
        title: Заголовок уведомления
        message: Текст уведомления
        data: Дополнительные данные (опционально)
        **kwargs: Дополнительные параметры
        
    Returns:
        bool: True если отправка успешна, False при ошибке
    """
    try:
        # Логируем отправку push
        logger.info(
            f"📲 PUSH SENT TO USER: {user_id}\n"
            f"   Title: {title}\n"
            f"   Message: {message[:100]}{'...' if len(message) > 100 else ''}\n"
            f"   Data: {data}"
        )
        
        # Имитируем успешную отправку
        print(f"📲 [PUSH] TO USER: {user_id}")
        print(f"   TITLE: {title}")
        print(f"   MESSAGE: {message}")
        if data:
            print(f"   DATA: {data}")
        print("   ✅ Push notification sent successfully!")
        print("-" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send push notification to user {user_id}: {str(e)}")
        print(f"❌ [PUSH ERROR] Failed to send to user {user_id}: {str(e)}")
        return False


# Предопределенные шаблоны уведомлений для различных событий

def send_order_confirmation_email(user_email: str, order_number: str, order_total: str) -> bool:
    """
    Отправляет email подтверждения заказа.
    
    Args:
        user_email: Email покупателя
        order_number: Номер заказа
        order_total: Сумма заказа
        
    Returns:
        bool: Результат отправки
    """
    subject = f"Ваш заказ №{order_number} принят"
    message = (
        f"Здравствуйте!\n\n"
        f"Ваш заказ №{order_number} успешно принят и обрабатывается.\n"
        f"Сумма заказа: {order_total}\n\n"
        f"Мы уведомим вас о статусе доставки.\n\n"
        f"С уважением,\n"
        f"Команда Calliope"
    )
    
    return send_email(
        to_email=user_email,
        subject=subject,
        message=message
    )


def send_welcome_email(user_email: str, user_name: str) -> bool:
    """
    Отправляет приветственное письмо новому пользователю.
    
    Args:
        user_email: Email нового пользователя
        user_name: Имя пользователя
        
    Returns:
        bool: Результат отправки
    """
    subject = "Добро пожаловать в Calliope!"
    message = (
        f"Здравствуйте, {user_name}!\n\n"
        f"Добро пожаловать в наш интернет-магазин Calliope!\n\n"
        f"Мы рады видеть вас среди наших клиентов.\n"
        f"Теперь вы можете:\n"
        f"- Просматривать каталог товаров\n"
        f"- Добавлять товары в корзину\n"
        f"- Оформлять заказы\n"
        f"- Отслеживать статус доставки\n\n"
        f"Если у вас есть вопросы, не стесняйтесь обращаться к нам.\n\n"
        f"С уважением,\n"
        f"Команда Calliope"
    )
    
    return send_email(
        to_email=user_email,
        subject=subject,
        message=message
    )


def send_order_shipped_email(user_email: str, order_number: str, tracking_number: Optional[str] = None) -> bool:
    """
    Отправляет уведомление об отправке заказа.
    
    Args:
        user_email: Email покупателя
        order_number: Номер заказа
        tracking_number: Трек-номер для отслеживания (опционально)
        
    Returns:
        bool: Результат отправки
    """
    subject = f"Ваш заказ №{order_number} в пути!"
    message = (
        f"Здравствуйте!\n\n"
        f"Отличные новости! Ваш заказ №{order_number} отправлен и уже в пути.\n\n"
    )
    
    if tracking_number:
        message += (
            f"Трек-номер для отслеживания: {tracking_number}\n"
            f"Вы можете отследить посылку на сайте транспортной компании.\n\n"
        )
    
    message += (
        f"Ожидаемое время доставки: 2-5 рабочих дней.\n\n"
        f"Спасибо за покупку!\n\n"
        f"С уважением,\n"
        f"Команда Calliope"
    )
    
    return send_email(
        to_email=user_email,
        subject=subject,
        message=message
    )
