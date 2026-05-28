from celery import shared_task
from mailing.services import send_mailing


@shared_task
def send_mailing_task(mailing_id):
    """Celery задача для отправки рассылки"""
    return send_mailing(mailing_id)