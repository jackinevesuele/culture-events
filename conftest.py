from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.utils.timezone import localdate

from agenda.models import Event, Interest, Recommendation, Visitor


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(
        "anna", email="anna@example.com", password="VisitCulture!2026", first_name="Анна",
    )


@pytest.fixture
def other_user(db):
    return get_user_model().objects.create_user("boris", password="AnotherVisit!2026")


@pytest.fixture
def tag(db):
    return Interest.objects.create(name="Музыка")


@pytest.fixture
def visitor(user, tag):
    profile = Visitor.objects.create(account=user, name="Анна", age=20, budget=1000)
    profile.interests.add(tag)
    return profile


@pytest.fixture
def other_visitor(other_user, tag):
    profile = Visitor.objects.create(account=other_user, name="Борис", age=25, budget=2000)
    profile.interests.add(tag)
    return profile


@pytest.fixture
def event_factory(tag):
    def create(**kwargs):
        data = {"name": "Концерт", "date": localdate()+timedelta(days=2), "price": 500,
                "min_age": 12, "active": True, **kwargs}
        event = Event.objects.create(**data)
        event.interests.add(tag)
        return event
    return create


@pytest.fixture
def event(event_factory):
    return event_factory()


@pytest.fixture
def record(visitor, event):
    return Recommendation.objects.create(
        visitor=visitor, event=event, score=1, status="saved", note="Моя личная заметка",
    )


@pytest.fixture
def authenticated_client(user):
    client = Client()
    client.force_login(user)
    return client
