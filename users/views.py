from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from agenda.mixins import DataMixin
from .forms import ProfileForm, RegistrationForm


class RegisterView(DataMixin, CreateView):
    form_class = RegistrationForm
    template_name = "agenda/edit.html"
    success_url = reverse_lazy("agenda:signup_done")
    title = "Создать аккаунт"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("agenda:recommendations")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "heading": self.title,
                "submit": "Зарегистрироваться"}


class RegistrationDoneView(LoginRequiredMixin, DataMixin, TemplateView):
    template_name = "registration/signup_done.html"
    title = "Аккаунт создан"


class AccountProfileView(LoginRequiredMixin, DataMixin, UpdateView):
    form_class = ProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("agenda:account")
    title = "Учётная запись"

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Данные учётной записи сохранены.")
        return response
