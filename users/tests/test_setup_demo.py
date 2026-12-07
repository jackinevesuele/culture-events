from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

from agenda.models import Event


def test_setup_demo_creates_admin_and_is_repeatable(db, settings):
    settings.DEBUG = True
    call_command("setup_demo", stdout=StringIO())
    admin = get_user_model().objects.get(username="admin")
    assert admin.is_active and admin.is_staff and admin.is_superuser
    assert admin.check_password("1234")
    assert Event.objects.count() == 8
    admin.set_password("MyChangedPassword!2026")
    admin.save(update_fields=["password"])
    call_command("setup_demo", stdout=StringIO())
    admin.refresh_from_db()
    assert admin.check_password("MyChangedPassword!2026")
    assert Event.objects.count() == 8
    assert get_user_model().objects.filter(username="admin").count() == 1


def test_setup_demo_rejects_non_development_mode(db, settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG=1"):
        call_command("setup_demo", stdout=StringIO())
    assert not get_user_model().objects.exists()


def test_setup_demo_does_not_promote_existing_user(db, settings):
    settings.DEBUG = True
    account = get_user_model().objects.create_user("admin", password="KeepPassword!2026")
    with pytest.raises(CommandError, match="уже занят"):
        call_command("setup_demo", stdout=StringIO())
    account.refresh_from_db()
    assert not account.is_staff and not account.is_superuser
    assert account.check_password("KeepPassword!2026")
    assert not Event.objects.exists()


def test_toolbar_is_not_loaded_in_tests(settings):
    assert not settings.DEBUG_TOOLBAR_ENABLED
    assert "debug_toolbar" not in settings.INSTALLED_APPS
