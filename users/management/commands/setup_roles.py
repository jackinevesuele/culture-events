from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Создаёт учебные группы; при --editor/--reviewer назначает их существующему логину"

    def add_arguments(self, parser):
        parser.add_argument("--editor")
        parser.add_argument("--reviewer")

    @transaction.atomic
    def handle(self, *args, **options):
        for option, name, codes in (
            ("editor", "Редакторы афиши", ("add_event", "change_event", "view_event")),
            ("reviewer", "Кураторы рекомендаций", ("review_recommendation",)),
        ):
            permissions = list(Permission.objects.filter(
                content_type__app_label="agenda", codename__in=codes,
            ))
            if len(permissions) != len(codes):
                raise CommandError("Сначала выполните migrate.")
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.add(*permissions)
            if options[option]:
                try:
                    user = get_user_model().objects.get(username=options[option])
                except get_user_model().DoesNotExist as exc:
                    raise CommandError("Пользователь не найден.") from exc
                user.groups.add(group)
            self.stdout.write(self.style.SUCCESS(f"Группа готова: {name}"))
