from datetime import timedelta

import pytest
from django.utils.timezone import localdate

from agenda.forms import CommentForm, EventForm, RecommendationForm, VisitorForm


@pytest.mark.parametrize("field,value", [
    ("price", -1), ("min_age", 121), ("date", "bad"), ("name", ""),
])
def test_event_form_rejects_bad_fields(tag, field, value):
    data = {"name": "Выставка", "date": localdate().isoformat(), "price": 500,
            "min_age": 0, "interests": [tag.pk], "active": "on", field: value}
    form = EventForm(data)
    assert not form.is_valid()
    assert field in form.errors


def test_form_rejects_new_past_event_but_allows_existing_description(event, tag):
    yesterday = localdate()-timedelta(days=1)
    data = {"name": event.name, "date": yesterday, "price": 500, "min_age": 12,
            "interests": [tag.pk], "active": "on"}
    assert "date" in EventForm(data).errors
    event.date = yesterday
    event.save()
    edit = EventForm({**data, "description": "Уточнение"}, instance=event)
    assert edit.is_valid(), edit.errors


@pytest.mark.parametrize("age,budget", [(121, 500), (20, -1), (-1, 0)])
def test_visitor_form_limits(age, budget, db):
    form = VisitorForm({"name": "Имя", "age": age, "budget": budget})
    assert not form.is_valid()


@pytest.mark.parametrize("data", [{"status": "unknown"}, {"status": "saved", "note": "x"*501}])
def test_record_form_validation(data, db):
    assert not RecommendationForm(data).is_valid()


@pytest.mark.parametrize("body", ["", "   ", "x"*1001])
def test_comment_form_validation(body, db):
    assert not CommentForm({"body": body}).is_valid()
