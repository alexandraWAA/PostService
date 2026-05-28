from django.core.management.base import BaseCommand
from mailing.services import send_mailing
from mailing.models import Mailing


class Command(BaseCommand):
    help = 'Запускает рассылку по ID'

    def add_arguments(self, parser):
        parser.add_argument('mailing_id', type=int, help='ID рассылки')

    def handle(self, *args, **options):
        mailing_id = options['mailing_id']

        try:
            mailing = Mailing.objects.get(pk=mailing_id)
        except Mailing.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Рассылка {mailing_id} не найдена'))
            return

        if not mailing.can_send_now():
            self.stdout.write(self.style.ERROR(
                f'Рассылка {mailing_id} не может быть отправлена. '
                f'Текущее время должно быть между {mailing.start_time} и {mailing.end_time}'
            ))
            return

        self.stdout.write(f'Запуск рассылки {mailing_id}...')
        result = send_mailing(mailing_id)

        if result:
            self.stdout.write(self.style.SUCCESS(f'Рассылка {mailing_id} успешно выполнена'))
        else:
            self.stdout.write(self.style.ERROR(f'Ошибка при выполнении рассылки {mailing_id}'))