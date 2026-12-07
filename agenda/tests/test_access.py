import pytest
from django.urls import reverse

from agenda.models import Comment, Recommendation


@pytest.mark.parametrize("name", ["saved", "account", "profile", "recommendations"])
def test_anonymous_redirects_to_login(client, name):
    url = reverse(f"agenda:{name}")
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == reverse("agenda:login") + "?next=" + url


def test_saved_list_is_private(authenticated_client, record, other_visitor, event_factory):
    Recommendation.objects.create(
        visitor=other_visitor, event=event_factory(name="Чужое"), score=1,
    )
    response = authenticated_client.get(reverse("agenda:saved"))
    assert list(response.context["records"]) == [record]


@pytest.mark.parametrize("name,method", [
    ("saved_detail", "get"), ("saved_edit", "get"),
    ("saved_edit", "post"), ("saved_cancel", "post"),
])
def test_foreign_records_cannot_be_accessed(client, record, other_user, name, method):
    client.force_login(other_user)
    response = getattr(client, method)(
        reverse(f"agenda:{name}", args=[record.pk]), {"status": "dismissed", "note": "Подмена"},
    )
    assert response.status_code == 404
    record.refresh_from_db()
    assert record.status == "saved"
    assert record.note == "Моя личная заметка"


def test_owner_can_edit_and_cancel(authenticated_client, record, other_visitor):
    url = reverse("agenda:saved_edit", args=[record.pk])
    response = authenticated_client.post(url, {
        "note": "Новая заметка", "status": "saved", "visitor": other_visitor.pk,
    })
    assert response.status_code == 302
    record.refresh_from_db()
    assert record.note == "Новая заметка"
    assert record.visitor != other_visitor
    cancel = reverse("agenda:saved_cancel", args=[record.pk])
    assert authenticated_client.get(cancel).status_code == 405
    assert authenticated_client.post(cancel).status_code == 302
    record.refresh_from_db()
    assert record.status == "dismissed"


def test_create_assigns_owner_and_prevents_duplicates(
    authenticated_client, visitor, event, other_visitor,
):
    url = reverse("agenda:saved_create", args=[event.pk])
    data = {"status": "saved", "note": "Пойду", "visitor": other_visitor.pk, "score": 99}
    response = authenticated_client.post(url, data)
    assert response.status_code == 302
    record = Recommendation.objects.get(event=event, visitor=visitor)
    assert record.score == 1
    assert authenticated_client.post(url, data).status_code == 200
    assert Recommendation.objects.filter(event=event, visitor=visitor).count() == 1


def test_dismissed_can_be_restored(authenticated_client, record):
    authenticated_client.post(reverse("agenda:saved_cancel", args=[record.pk]))
    authenticated_client.post(reverse("agenda:saved_edit", args=[record.pk]),
                              {"status": "saved", "note": "Снова интересует"})
    record.refresh_from_db()
    assert record.status == "saved"


def test_comment_author_is_assigned_and_delete_is_private(
    authenticated_client, user, event, other_user, client,
):
    response = authenticated_client.post(reverse("agenda:comment_create", args=[event.pk]),
                                         {"body": "Жду концерт", "author": other_user.pk})
    assert response.status_code == 302
    comment = Comment.objects.get()
    assert comment.author == user
    url = reverse("agenda:comment_delete", args=[comment.pk])
    client.force_login(other_user)
    assert client.post(url).status_code == 404
    assert authenticated_client.get(url).status_code == 405
    assert authenticated_client.post(url).status_code == 302
    assert not Comment.objects.exists()
