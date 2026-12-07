from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Count, F, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.functional import cached_property
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import (
    CommentForm, EventFilterForm, EventForm, RecommendationFilterForm,
    RecommendationForm, VisitorForm,
)
from .mixins import DataMixin
from .models import Comment, Event, Interest, Recommendation, Visitor
from .selectors import (
    EVENT_SORT, MATCH_SORT, matching_events, search_events, statistics,
    upcoming_events, with_tags,
)


class HomeView(DataMixin, TemplateView):
    template_name = "agenda/home.html"
    title = "Ближайшие культурные события"

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "events": with_tags(upcoming_events())[:3]}


def apply_filters(events, form, orders, default):
    if not form.is_valid():
        return events.none()
    options = form.cleaned_data
    return search_events(
        events, options["q"], options["interest"], options["start"], options["price"],
    ).order_by(*orders[options["sort"] or default])


class EventListView(DataMixin, ListView):
    model = Event
    template_name = "agenda/events.html"
    context_object_name = "events"
    title = "Афиша"

    @cached_property
    def filter_form(self):
        return EventFilterForm(self.request.GET)

    def get_queryset(self):
        return with_tags(apply_filters(upcoming_events(), self.filter_form, EVENT_SORT, "date"))

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "form": self.filter_form}


class EventDetailView(DataMixin, DetailView):
    model = Event
    template_name = "agenda/event.html"
    context_object_name = "event"
    title = "Мероприятие"

    def get_queryset(self):
        events = Event.objects.all() if self.request.user.has_perm("agenda.change_event") \
            else Event.objects.filter(active=True)
        return with_tags(events)

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs),
                "comments": self.object.comments.select_related("author"),
                "comment_form": CommentForm()}


class InterestListView(DataMixin, ListView):
    template_name = "agenda/interests.html"
    context_object_name = "interests"
    paginate_by = None
    title = "Интересы"

    def get_queryset(self):
        return Interest.objects.annotate(total=Count(
            "events", filter=Q(events__active=True, events__date__gte=localdate()),
        ))


class VisitorProfileView(LoginRequiredMixin, DataMixin, UpdateView):
    form_class = VisitorForm
    template_name = "agenda/edit.html"
    success_url = reverse_lazy("agenda:recommendations")
    title = "Мои интересы и бюджет"

    def get_object(self, queryset=None):
        return Visitor.objects.filter(account=self.request.user).first()

    def form_valid(self, form):
        form.instance.account = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Профиль сохранён.")
        return response

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "heading": self.title,
                "submit": "Сохранить профиль"}


def visit_recommendations(visitor, mode):
    if mode in (Recommendation.Status.SAVED, Recommendation.Status.DISMISSED):
        return Event.objects.filter(
            recommendations__visitor=visitor, recommendations__status=mode,
        ).annotate(score=F("recommendations__score"), state=Value(mode))
    state = visitor.recommendations.filter(event_id=OuterRef("pk")).values("status")[:1]
    return matching_events(visitor).annotate(
        state=Coalesce(Subquery(state), Value(Recommendation.Status.NEW)),
    )


class RecommendationListView(LoginRequiredMixin, DataMixin, ListView):
    template_name = "agenda/recommendations.html"
    context_object_name = "events"
    title = "Рекомендации"

    @cached_property
    def visitor(self):
        return Visitor.objects.filter(account=self.request.user).first()

    @cached_property
    def filter_form(self):
        return RecommendationFilterForm(self.request.GET)

    def get_queryset(self):
        events = Event.objects.none()
        if self.visitor and self.filter_form.is_valid():
            events = apply_filters(visit_recommendations(
                self.visitor, self.filter_form.cleaned_data["status"],
            ), self.filter_form, MATCH_SORT, "score")
        return with_tags(events)

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "visitor": self.visitor,
                "form": self.filter_form}


@login_required
@require_POST
def recommendation_change(request, pk, action):
    visitor = get_object_or_404(Visitor, account=request.user)
    if action == "restore":
        record = get_object_or_404(visitor.recommendations, event_id=pk)
        record.status = Recommendation.Status.NEW
        record.save(update_fields=["status"])
        messages.success(request, "Статус рекомендации сброшен.")
    else:
        status = {"save": Recommendation.Status.SAVED,
                  "dismiss": Recommendation.Status.DISMISSED}.get(action)
        if status is None:
            raise Http404
        event = get_object_or_404(matching_events(visitor), pk=pk)
        Recommendation.objects.update_or_create(
            visitor=visitor, event=event, defaults={"score": event.score, "status": status},
        )
        messages.success(request, "Рекомендация обновлена.")
    return redirect("agenda:recommendations")


class EventFormMixin(DataMixin):
    model = Event
    form_class = EventForm
    template_name = "agenda/edit.html"
    raise_exception = True

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Мероприятие сохранено.")
        return response

    def get_success_url(self):
        if not self.object.active and not self.request.user.has_perm("agenda.change_event"):
            return reverse_lazy("agenda:events")
        return self.object.get_absolute_url()

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "heading": self.title,
                "submit": "Сохранить мероприятие", "upload": True}


class EventCreateView(PermissionRequiredMixin, EventFormMixin, CreateView):
    permission_required = "agenda.add_event"
    title = "Новое мероприятие"


class EventUpdateView(PermissionRequiredMixin, EventFormMixin, UpdateView):
    permission_required = "agenda.change_event"
    title = "Редактирование мероприятия"


class StatsView(DataMixin, TemplateView):
    template_name = "agenda/stats.html"
    title = "Статистика афиши"

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), **statistics()}


class OwnedRecommendationMixin(LoginRequiredMixin, DataMixin):
    model = Recommendation
    context_object_name = "record"

    def get_queryset(self):
        return Recommendation.objects.for_user(self.request.user).select_related(
            "event", "visitor",
        )


class SavedListView(OwnedRecommendationMixin, ListView):
    template_name = "agenda/saved_list.html"
    context_object_name = "records"
    title = "Мои записи"

    def get_queryset(self):
        records = super().get_queryset()
        status = self.request.GET.get("status")
        if status in Recommendation.Status.values:
            records = records.filter(status=status)
        return records


class RecommendationDetailView(OwnedRecommendationMixin, DetailView):
    template_name = "agenda/saved_detail.html"
    title = "Личная запись"


class RecommendationUpdateView(OwnedRecommendationMixin, UpdateView):
    form_class = RecommendationForm
    template_name = "agenda/edit.html"
    title = "Изменить личную запись"

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "heading": self.title, "submit": "Сохранить"}


class RecommendationCreateView(LoginRequiredMixin, DataMixin, CreateView):
    model = Recommendation
    form_class = RecommendationForm
    template_name = "agenda/edit.html"
    title = "Сохранить мероприятие"

    @cached_property
    def visitor(self):
        return get_object_or_404(Visitor, account=self.request.user)

    @cached_property
    def event(self):
        return get_object_or_404(
            matching_events(self.visitor, include_dismissed=True), pk=self.kwargs["event_pk"],
        )

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "heading": self.title,
                "submit": "Сохранить", "event": self.event}

    def get_initial(self):
        return {"status": Recommendation.Status.SAVED}

    def form_valid(self, form):
        form.instance.visitor = self.visitor
        form.instance.event = self.event
        form.instance.score = self.event.score
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            if not Recommendation.objects.filter(visitor=self.visitor, event=self.event).exists():
                raise
            form.add_error(None, "Запись уже существует. Откройте её в разделе «Мои записи».")
            return self.form_invalid(form)


@login_required
@require_POST
def recommendation_cancel(request, pk):
    record = get_object_or_404(Recommendation.objects.for_user(request.user), pk=pk)
    record.status = Recommendation.Status.DISMISSED
    record.save(update_fields=["status"])
    return redirect(record)


class RecommendationReviewView(PermissionRequiredMixin, DataMixin, ListView):
    permission_required = "agenda.review_recommendation"
    template_name = "agenda/saved_list.html"
    context_object_name = "records"
    title = "Обзор рекомендаций"
    queryset = Recommendation.objects.select_related("visitor", "event")


class CommentCreateView(LoginRequiredMixin, CreateView):
    form_class = CommentForm
    http_method_names = ["post", "options"]

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.event = get_object_or_404(Event, pk=self.kwargs["pk"], active=True)
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Введите комментарий от 1 до 1000 символов.")
        return redirect("agenda:event", pk=self.kwargs["pk"])

    def get_success_url(self):
        return self.object.event.get_absolute_url()


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk, author=request.user)
    event = comment.event
    comment.delete()
    return redirect(event)


def not_found(request, exception):
    return render(request, "404.html", status=404)


def permission_denied(request, exception):
    return render(request, "403.html", status=403)


def csrf_failure(request, reason=""):
    return render(request, "403_csrf.html", status=403)
