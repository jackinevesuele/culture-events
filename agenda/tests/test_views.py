from datetime import timedelta

import pytest
from django.urls import resolve, reverse
from django.utils.timezone import localdate

from agenda import views


@pytest.mark.parametrize("name,cls,args", [
    ("home", views.HomeView, []), ("events", views.EventListView, []),
    ("event", views.EventDetailView, [1]), ("event_create", views.EventCreateView, []),
    ("event_edit", views.EventUpdateView, [1]), ("stats", views.StatsView, []),
    ("saved", views.SavedListView, []), ("saved_detail", views.RecommendationDetailView, [1]),
    ("saved_edit", views.RecommendationUpdateView, [1]),
])
def test_url_uses_cbv(name, cls, args):
    match = resolve(reverse(f"agenda:{name}", args=args))
    assert match.func.view_class is cls


@pytest.mark.parametrize("name", ["home", "events", "interests", "stats"])
def test_public_pages(client, event, name):
    response = client.get(reverse(f"agenda:{name}"))
    assert response.status_code == 200
    assert response.context["title"]


def test_detail_and_missing_object(client, event):
    response = client.get(event.get_absolute_url())
    assert response.status_code == 200
    assert response.context["event"] == event
    assert client.get(reverse("agenda:event", args=[event.pk+99])).status_code == 404


@pytest.mark.parametrize("page,number", [("2", 2), ("bad", 1), ("999", 2), ("0", 2)])
def test_cbv_pagination_preserves_filters(client, event_factory, page, number):
    for i in range(8):
        event_factory(name=f"Джаз {i}")
    event_factory(name="Не подходит", active=False)
    response = client.get(reverse("agenda:events"), {"q": "Джаз", "sort": "price", "page": page})
    context = response.context
    assert context["page_obj"].number == number
    assert context["page"] is context["page_obj"]
    assert context["paginator"].count == 8
    assert "sort=price" in response.content.decode()
    assert all("Джаз" in event.name for event in context["events"])


@pytest.mark.parametrize("overrides", [
    {"active": False}, {"date": localdate()-timedelta(days=1)}, {"price": 1001}, {"min_age": 21},
])
def test_recommendations_respect_business_rules(
    authenticated_client, visitor, event_factory, overrides,
):
    allowed = event_factory(name="Подходит")
    excluded = event_factory(name="Не подходит", **overrides)
    response = authenticated_client.get(reverse("agenda:recommendations"))
    assert allowed in response.context["events"]
    assert excluded not in response.context["events"]
