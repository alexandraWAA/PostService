from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from mailing.models import Mailing, Client, Message


class Command(BaseCommand):
    help = 'Создает группы и права доступа'

    def handle(self, *args, **options):
        # Создание группы "Менеджер"
        manager_group, _ = Group.objects.get_or_create(name='Менеджер')

        # Права для менеджера
        mailing_content_type = ContentType.objects.get_for_model(Mailing)
        client_content_type = ContentType.objects.get_for_model(Client)

        permissions = [
            ('can_view_all_mailings', 'Может просматривать все рассылки'),
            ('can_disable_mailings', 'Может отключать рассылки'),
        ]

        for codename, name in permissions:
            permission, _ = Permission.objects.get_or_create(
                codename=codename,
                name=name,
                content_type=mailing_content_type,
            )
            manager_group.permissions.add(permission)

        # Право на просмотр всех клиентов
        view_client_permission, _ = Permission.objects.get_or_create(
            codename='can_view_all_clients',
            name='Может просматривать всех клиентов',
            content_type=client_content_type,
        )
        manager_group.permissions.add(view_client_permission)

        self.stdout.write(self.style.SUCCESS('Группы и права успешно созданы'))