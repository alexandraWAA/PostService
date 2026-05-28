from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """Кастомная модель пользователя с email в качестве логина"""
    username = None
    email = models.EmailField(_('email address'), unique=True)

    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)

    is_active = models.BooleanField(default=False)  # Требуется подтверждение email
    email_verified = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        permissions = [
            ('can_block_users', 'Может блокировать пользователей'),
        ]

    def __str__(self):
        return self.email

    def block(self):
        """Блокировка пользователя"""
        self.is_active = False
        self.save()

    def unblock(self):
        """Разблокировка пользователя"""
        self.is_active = True
        self.save()