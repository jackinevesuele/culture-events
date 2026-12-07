from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Собственная модель с совместимой с ПР11 схемой хранения."""

    class Meta:
        db_table = "auth_user"
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    @property
    def display_name(self):
        return self.get_full_name() or self.username
