from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.urls import reverse


def test_groups_and_custom_permission(client, user, record):
    url = reverse("agenda:review")
    client.force_login(user)
    assert client.get(url).status_code == 403
    call_command("setup_roles", reviewer=user.username)
    assert client.get(url).status_code == 200
    user.refresh_from_db()
    assert user.groups.filter(name="Кураторы рекомендаций").exists()
    call_command("setup_roles", editor=user.username)
    assert client.get(reverse("agenda:event_create")).status_code == 200
    permission = Permission.objects.get(codename="review_recommendation")
    user.groups.clear()
    user.user_permissions.add(permission)
    assert client.get(url).status_code == 200
    user.user_permissions.remove(permission)
    assert client.get(url).status_code == 403


def test_admin_link_requires_staff(client, user):
    client.force_login(user)
    home = reverse("agenda:home")
    assert 'href="/admin/"' not in client.get(home).content.decode()
    user.is_staff = True
    user.save(update_fields=["is_staff"])
    assert 'href="/admin/"' in client.get(home).content.decode()
