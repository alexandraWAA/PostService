from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect, get_object_or_404
from django.core.cache import cache
from django.utils import timezone
from mailing.models import Client, Message, Mailing, Attempt
from mailing.forms import ClientForm, MessageForm, MailingForm
from mailing.services import send_mailing, get_mailing_statistics, get_dashboard_stats
from mailing.tasks import send_mailing_task


class IndexView(LoginRequiredMixin, TemplateView):
    template_name = 'mailing/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['stats'] = get_dashboard_stats(self.request.user)
        context['recent_mailings'] = Mailing.objects.filter(owner=self.request.user)[:5]
        return context


# ==================== CRUD для клиентов ====================

class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'mailing/client_list.html'
    context_object_name = 'clients'
    paginate_by = 20

    def get_queryset(self):
        if self.request.user.has_perm('mailing.can_view_all_clients'):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'
    success_url = reverse_lazy('mailing:client_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Клиент успешно добавлен')
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailing/client_form.html'

    def get_queryset(self):
        if self.request.user.has_perm('mailing.can_view_all_clients'):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)

    def get_success_url(self):
        return reverse_lazy('mailing:client_list')

    def form_valid(self, form):
        messages.success(self.request, 'Клиент успешно обновлен')
        return super().form_valid(form)


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'mailing/client_confirm_delete.html'
    success_url = reverse_lazy('mailing:client_list')

    def get_queryset(self):
        if self.request.user.has_perm('mailing.can_view_all_clients'):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Клиент успешно удален')
        return super().delete(request, *args, **kwargs)


# ==================== CRUD для сообщений ====================

class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = 'mailing/message_list.html'
    context_object_name = 'messages'
    paginate_by = 20

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'
    success_url = reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Сообщение успешно создано')
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailing/message_form.html'

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)

    def get_success_url(self):
        return reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        messages.success(self.request, 'Сообщение успешно обновлено')
        return super().form_valid(form)


class MessageDeleteView(LoginRequiredMixin, DeleteView):
    model = Message
    template_name = 'mailing/message_confirm_delete.html'
    success_url = reverse_lazy('mailing:message_list')

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Сообщение успешно удалено')
        return super().delete(request, *args, **kwargs)


# ==================== CRUD для рассылок ====================

class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = 'mailing/mailing_list.html'
    context_object_name = 'mailings'
    paginate_by = 20

    def get_queryset(self):
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return Mailing.objects.all().prefetch_related('message', 'owner')
        return Mailing.objects.filter(owner=self.request.user).prefetch_related('message')


class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = 'mailing/mailing_detail.html'
    context_object_name = 'mailing'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['statistics'] = get_mailing_statistics(self.object)
        return context


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'
    success_url = reverse_lazy('mailing:mailing_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'Рассылка успешно создана')
        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailing/mailing_form.html'

    def get_queryset(self):
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse_lazy('mailing:mailing_detail', args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, 'Рассылка успешно обновлена')
        return super().form_valid(form)


class MailingDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Mailing
    template_name = 'mailing/mailing_confirm_delete.html'
    success_url = reverse_lazy('mailing:mailing_list')

    def test_func(self):
        user = self.request.user
        obj = self.get_object()
        return user == obj.owner or user.has_perm('mailing.can_disable_mailings')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Рассылка успешно удалена')
        return super().delete(request, *args, **kwargs)


class MailingDisableView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Mailing
    fields = []
    success_url = reverse_lazy('mailing:mailing_list')

    def test_func(self):
        return self.request.user.has_perm('mailing.can_disable_mailings')

    def form_valid(self, form):
        self.object.is_disabled = True
        self.object.status = Mailing.STATUS_DISABLED
        self.object.save()
        messages.success(self.request, f'Рассылка #{self.object.pk} отключена')
        return super().form_valid(form)


class MailingSendView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Mailing

    def test_func(self):
        user = self.request.user
        obj = self.get_object()
        return user == obj.owner or user.has_perm('mailing.can_disable_mailings')

    def get(self, request, *args, **kwargs):
        mailing = self.get_object()
        mailing.update_status()

        if not mailing.can_send_now():
            messages.error(request, 'Рассылка не может быть отправлена в данный момент')
        else:
            send_mailing_task.delay(mailing.pk)
            messages.success(request, f'Рассылка #{mailing.pk} запущена в обработку')

        return redirect('mailing:mailing_detail', pk=mailing.pk)


class AttemptListView(LoginRequiredMixin, ListView):
    model = Attempt
    template_name = 'mailing/attempt_list.html'
    context_object_name = 'attempts'
    paginate_by = 50

    def get_queryset(self):
        mailing_id = self.kwargs.get('mailing_id')
        if mailing_id:
            mailing = get_object_or_404(Mailing, pk=mailing_id)
            if self.request.user == mailing.owner or self.request.user.has_perm('mailing.can_view_all_mailings'):
                return Attempt.objects.filter(mailing=mailing).select_related('client')
        return Attempt.objects.none()