from django.contrib.auth import views as auth_views
from django.urls import path

from users import views as user_views
from users.forms import LoginForm

from . import views

app_name = "agenda"
urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("events/", views.EventListView.as_view(), name="events"),
    path("events/new/", views.EventCreateView.as_view(), name="event_create"),
    path("events/<int:pk>/", views.EventDetailView.as_view(), name="event"),
    path("events/<int:pk>/edit/", views.EventUpdateView.as_view(), name="event_edit"),
    path("events/<int:pk>/comments/", views.CommentCreateView.as_view(), name="comment_create"),
    path("comments/<int:pk>/delete/", views.comment_delete, name="comment_delete"),
    path("interests/", views.InterestListView.as_view(), name="interests"),
    path("recommendations/", views.RecommendationListView.as_view(), name="recommendations"),
    path("recommendations/review/", views.RecommendationReviewView.as_view(), name="review"),
    path("saved/", views.SavedListView.as_view(), name="saved"),
    path("saved/new/<int:event_pk>/", views.RecommendationCreateView.as_view(),
         name="saved_create"),
    path("saved/<int:pk>/", views.RecommendationDetailView.as_view(), name="saved_detail"),
    path("saved/<int:pk>/edit/", views.RecommendationUpdateView.as_view(), name="saved_edit"),
    path("saved/<int:pk>/cancel/", views.recommendation_cancel, name="saved_cancel"),
    path("recommendations/<int:pk>/<str:action>/", views.recommendation_change,
         name="recommendation_change"),
    path("stats/", views.StatsView.as_view(), name="stats"),
    path("account/signup/", user_views.RegisterView.as_view(), name="signup"),
    path("account/signup/done/", user_views.RegistrationDoneView.as_view(), name="signup_done"),
    path("account/login/", auth_views.LoginView.as_view(authentication_form=LoginForm),
         name="login"),
    path("account/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("account/profile/", views.VisitorProfileView.as_view(), name="profile"),
    path("account/", user_views.AccountProfileView.as_view(), name="account"),
    path("account/password/change/", auth_views.PasswordChangeView.as_view(
        success_url="/account/password/change/done/"), name="password_change"),
    path("account/password/change/done/", auth_views.PasswordChangeDoneView.as_view(),
         name="password_change_done"),
    path("account/password/reset/", auth_views.PasswordResetView.as_view(
        success_url="/account/password/reset/sent/"), name="password_reset"),
    path("account/password/reset/sent/", auth_views.PasswordResetDoneView.as_view(),
         name="password_reset_done"),
    path("account/password/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        success_url="/account/password/reset/complete/"), name="password_reset_confirm"),
    path("account/password/reset/complete/", auth_views.PasswordResetCompleteView.as_view(),
         name="password_reset_complete"),
]
