"""Маршруты приложения participations."""

from django.urls import path

from . import views

app_name = "participations"

urlpatterns = [
    path("", views.participations, name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("add/", views.add_participation, name="add"),
    path("<int:participation_id>/edit/", views.edit_participation,
         name="edit"),
    path("<int:participation_id>/cancel/", views.cancel_participation,
         name="cancel"),
    path(
        "<int:participation_id>/",
        views.participation_detail,
        name="detail",
    ),
]
