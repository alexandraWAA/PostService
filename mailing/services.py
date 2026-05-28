import logging
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from mailing.models import Mailing, Attempt, Client
from mailing.constants import ATTEMPT_STATUS_SUCCESS, ATTEMPT_STATUS_FAILED

logger = logging.getLogger(__name__)


def send_mailing(mailing_id):
    """
    Отправляет рассылку по ID.
    Использует batch для создания записей о попытках.
    """
    try:
        mailing = Mailing.objects.select_related('message').prefetch_related('recipients').get(pk=mailing_id)
    except Mailing.DoesNotExist:
        logger.error(f'Рассылка {mailing_id} не найдена')
        return False

    # Проверка возможности отправки
    if not mailing.can_send_now():
        logger.warning(f'Рассылка {mailing_id} не может быть отправлена (неправильное время или отключена)')
        return False

    recipients = mailing.recipients.all()
    message = mailing.message
    success_count = 0
    failed_count = 0

    attempts_to_create = []

    for recipient in recipients:
        try:
            # Отправка письма
            result = send_mail(
                subject=message.subject,
                message=message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )

            if result:
                status = ATTEMPT_STATUS_SUCCESS
                server_response = 'Письмо успешно отправлено'
                success_count += 1
            else:
                status = ATTEMPT_STATUS_FAILED
                server_response = 'Неизвестная ошибка при отправке'
                failed_count += 1

        except Exception as e:
            status = ATTEMPT_STATUS_FAILED
            server_response = str(e)
            failed_count += 1
            logger.error(f'Ошибка отправки письма {recipient.email}: {e}')

        # Создаем запись о попытке (batch)
        attempts_to_create.append(Attempt(
            status=status,
            server_response=server_response[:500] if server_response else '',
            mailing=mailing,
            client=recipient,
        ))

    # Массовое создание записей
    if attempts_to_create:
        Attempt.objects.bulk_create(attempts_to_create)

    logger.info(f'Рассылка {mailing_id} завершена. Успешно: {success_count}, Ошибок: {failed_count}')
    return True


def get_mailing_statistics(mailing):
    """Возвращает статистику по рассылке"""
    attempts = mailing.attempts.all()
    total = attempts.count()
    success = attempts.filter(status=ATTEMPT_STATUS_SUCCESS).count()
    failed = attempts.filter(status=ATTEMPT_STATUS_FAILED).count()

    return {
        'total': total,
        'success': success,
        'failed': failed,
        'success_rate': (success / total * 100) if total > 0 else 0,
    }


def get_dashboard_stats(user=None):
    """Возвращает статистику для главной страницы"""
    from django.core.cache import cache
    from django.db.models import Count, Q
    from django.utils import timezone

    cache_key = 'dashboard_stats'
    stats = cache.get(cache_key)

    if stats is None:
        now = timezone.now()

        queryset = Mailing.objects.all()
        if user and not user.has_perm('mailing.can_view_all_mailings'):
            queryset = queryset.filter(owner=user)

        total_mailings = queryset.count()

        active_mailings = queryset.filter(
            start_time__lte=now,
            end_time__gte=now,
            is_disabled=False
        ).exclude(status=Mailing.STATUS_DISABLED).count()

        total_clients = Client.objects.count()
        if user and not user.has_perm('mailing.can_view_all_mailings'):
            total_clients = Client.objects.filter(owner=user).count()

        stats = {
            'total_mailings': total_mailings,
            'active_mailings': active_mailings,
            'total_clients': total_clients,
        }

        cache.set(cache_key, stats, 300)  # Кеш на 5 минут

    return stats