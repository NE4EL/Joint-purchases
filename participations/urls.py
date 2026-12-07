"""Маршруты приложения participations."""

from django.urls import path

from . import views

app_name = "participations"

urlpatterns = [
    path("", views.ParticipationListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("add/", views.ParticipationCreateView.as_view(),
         name="add"),
    path("<int:participation_id>/edit/",
         views.ParticipationUpdateView.as_view(),
         name="edit"),
    path("<int:participation_id>/cancel/", views.cancel_participation,
         name="cancel"),
    path(
        "<int:participation_id>/",
        views.ParticipationDetailView.as_view(),
        name="detail",
    ),
]
