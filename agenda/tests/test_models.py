import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.urls import reverse

from agenda.models import Recommendation


def test_relations_and_absolute_urls(record, user, event):
    assert record.visitor.account == user
    assert record.event == event
    assert event.interests.get().name == "Музыка"
    assert str(event) == "Концерт"
    assert str(record) == "Анна · Концерт"
    assert record.get_absolute_url() == reverse("agenda:saved_detail", args=[record.pk])


def test_duplicate_recommendation_is_rejected(record):
    with pytest.raises(IntegrityError), transaction.atomic():
        Recommendation.objects.create(visitor=record.visitor, event=record.event, score=1)


@pytest.mark.parametrize("status", ["saved", "dismissed", "new"])
def test_queryset_status_and_owner(record, other_visitor, event_factory, status):
    record.status = status
    record.save()
    other = Recommendation.objects.create(
        visitor=other_visitor, event=event_factory(name="Чужое"), score=1,
    )
    mine = Recommendation.objects.for_user(record.visitor.account)
    assert list(mine) == [record]
    assert other not in mine
    assert mine.saved().exists() == (status == "saved")
    assert mine.dismissed().exists() == (status == "dismissed")
    assert mine.current().exists() == (status != "dismissed")
    assert not Recommendation.objects.for_user(AnonymousUser()).exists()
