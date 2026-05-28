from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_not_past_date(value):
    """Проверяет, что дата не в прошлом"""
    if value < timezone.now():
        raise ValidationError('Дата и время не могут быть в прошлом.')


def validate_start_before_end(start_time, end_time):
    """Проверяет, что start_time раньше end_time"""
    if start_time >= end_time:
        raise ValidationError('Дата начала должна быть раньше даты окончания.')