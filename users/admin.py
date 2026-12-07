from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from agenda.models import Visitor
from .forms import AdminRegistrationForm, AdminUserChangeForm
from .models import User


class VisitorInline(admin.StackedInline):
    model = Visitor
    extra = 0
    max_num = 1
    filter_horizontal = ("interests",)


@admin.register(User)
class CultureUserAdmin(UserAdmin):
    add_form = AdminRegistrationForm
    form = AdminUserChangeForm
    list_display = ("username", "first_name", "email", "is_staff")
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Контакты", {"fields": ("first_name", "email")}),
    )
    inlines = (VisitorInline,)
