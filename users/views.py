from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse_lazy
from users.forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from users.models import User
from users.tokens import email_verification_token


def register_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:index')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            # Отправка письма с подтверждением
            token = email_verification_token.make_token(user)
            verification_url = request.build_absolute_uri(
                reverse_lazy('users:register_confirm', args=[user.pk, token])
            )

            send_mail(
                subject='Подтверждение регистрации',
                message=f'Для завершения регистрации перейдите по ссылке: {verification_url}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            messages.success(request, 'На ваш email отправлена ссылка для подтверждения регистрации')
            return redirect('users:login')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def register_confirm_view(request, uid, token):
    try:
        user = User.objects.get(pk=uid)
    except User.DoesNotExist:
        messages.error(request, 'Пользователь не найден')
        return redirect('users:register')

    if email_verification_token.check_token(user, token):
        user.is_active = True
        user.email_verified = True
        user.save()
        login(request, user)
        messages.success(request, 'Email подтвержден! Регистрация завершена.')
        return redirect('mailing:index')
    else:
        messages.error(request, 'Ссылка подтверждения недействительна')
        return redirect('users:register')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('mailing:index')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=email, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {user.email}!')
                return redirect('mailing:index')
            else:
                messages.error(request, 'Неверный email или пароль')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки')
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы')
    return redirect('users:login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлен')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'users/profile.html', {'form': form})


class CustomPasswordResetView(PasswordResetView):
    template_name = 'users/password_reset.html'
    email_template_name = 'users/password_reset_email.html'
    success_url = reverse_lazy('users:password_reset_done')


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')