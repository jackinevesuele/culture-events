from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Готовит локальную демонстрацию: афиша, группы и администратор admin / 1234"

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Учебная настройка доступна только при DEBUG=1.")
        users = get_user_model().objects
        admin = users.filter(username="admin").first()
        if admin and not (admin.is_active and admin.is_staff and admin.is_superuser):
            raise CommandError("Логин admin уже занят другой учётной записью; она не изменена.")
        call_command("load_demo", stdout=self.stdout)
        call_command("setup_roles", stdout=self.stdout)
        if admin is None:
            users.create_superuser(username="admin", email="", password="1234")
            self.stdout.write(self.style.SUCCESS("Создан учебный администратор: admin / 1234"))
        else:
            self.stdout.write("Администратор admin уже существует. Его пароль сохранён.")
