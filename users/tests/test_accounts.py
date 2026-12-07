import re

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from users.forms import ProfileForm, RegistrationForm


def test_custom_model_hashes_passwords(user):
    assert user._meta.label == "users.User"
    assert user.password != "VisitCulture!2026"
    assert user.check_password("VisitCulture!2026")
    assert user.display_name == "Анна"
    second = get_user_model().objects.create_user("second", password="VisitCulture!2026")
    assert second.password != user.password


def test_registration_success_and_validation(client, db):
    data = {"username": "newuser", "first_name": "Максим", "email": "max@example.com",
            "password1": "RegisterCulture!2026", "password2": "RegisterCulture!2026"}
    response = client.post(reverse("agenda:signup"), data)
    assert response.url == reverse("agenda:signup_done")
    assert client.get(response.url).status_code == 200
    user = get_user_model().objects.get(username="newuser")
    assert user.check_password(data["password1"])
    assert client.session["_auth_user_id"] == str(user.pk)
    client.logout()
    bad = client.post(reverse("agenda:signup"), {**data, "username": "another"})
    assert "email" in bad.context["form"].errors
    assert not get_user_model().objects.filter(username="another").exists()


def test_weak_and_mismatched_passwords(db):
    form = RegistrationForm({"username": "new", "password1": "123", "password2": "456"})
    assert not form.is_valid()
    assert "password2" in form.errors


def test_login_logout_and_safe_next(client, user):
    login = reverse("agenda:login")
    assert client.post(login, {"username": user.username, "password": "wrong"}).status_code == 200
    response = client.post(login, {"username": user.username, "password": "VisitCulture!2026",
                                   "next": "https://untrusted.example/"})
    assert response.url == reverse("agenda:recommendations")
    assert client.get(reverse("agenda:logout")).status_code == 405
    assert client.post(reverse("agenda:logout")).status_code == 302
    assert "_auth_user_id" not in client.session


def test_profile_ignores_login_and_other_account(authenticated_client, user, other_user):
    response = authenticated_client.post(reverse("agenda:account"), {
        "username": "hacked", "pk": other_user.pk, "first_name": "Анна Мария",
        "last_name": "Иванова", "email": "new@example.com",
    })
    assert response.status_code == 302
    user.refresh_from_db()
    other_user.refresh_from_db()
    assert user.username == "anna"
    assert user.display_name == "Анна Мария Иванова"
    assert user.email == "new@example.com"
    assert other_user.first_name == ""
    assert "username" not in ProfileForm().fields


def test_password_change_keeps_session(authenticated_client, user):
    response = authenticated_client.post(reverse("agenda:password_change"), {
        "old_password": "VisitCulture!2026", "new_password1": "ChangedCulture!2026",
        "new_password2": "ChangedCulture!2026",
    })
    assert response.url == reverse("agenda:password_change_done")
    user.refresh_from_db()
    assert user.check_password("ChangedCulture!2026")
    assert authenticated_client.get(reverse("agenda:account")).status_code == 200


def test_password_reset_email_and_single_use_token(client, user, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    response = client.post(reverse("agenda:password_reset"), {"email": user.email})
    assert response.url == reverse("agenda:password_reset_done")
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [user.email]
    path = re.search(r"http://testserver(/\S+)", mail.outbox[0].body).group(1)
    token = path.strip("/").split("/")[-1]
    assert default_token_generator.check_token(user, token)
    confirm = client.get(path, follow=True)
    assert confirm.context["validlink"]
    response = client.post(confirm.request["PATH_INFO"], {
        "new_password1": "RecoveredCulture!2026", "new_password2": "RecoveredCulture!2026",
    })
    assert response.url == reverse("agenda:password_reset_complete")
    user.refresh_from_db()
    assert user.check_password("RecoveredCulture!2026")
    assert not default_token_generator.check_token(user, token)
    assert not client.get(path, follow=True).context["validlink"]


def test_reset_does_not_disclose_email(client, user, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    response = client.post(reverse("agenda:password_reset"), {"email": "missing@example.com"})
    assert response.url == reverse("agenda:password_reset_done")
    assert not mail.outbox
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    invalid = reverse("agenda:password_reset_confirm", args=[uid, "invalid-token"])
    assert not client.get(invalid).context["validlink"]


def test_custom_user_admin_add_and_edit(client, user):
    user.is_staff = True
    user.is_superuser = True
    user.save()
    client.force_login(user)
    assert client.get(reverse("admin:users_user_add")).status_code == 200
    assert client.get(reverse("admin:users_user_change", args=[user.pk])).status_code == 200
