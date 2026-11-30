"""Маршруты приложения purchases."""

from django.urls import path

from . import views

app_name = "purchases"

urlpatterns = [
    path("", views.purchases, name="list"),
    path("add/", views.add_purchase, name="add"),
    path("search/", views.search, name="search"),
    path("<int:purchase_id>/edit/", views.edit_purchase, name="edit"),
    path("<int:purchase_id>/", views.purchase_detail, name="detail"),
    path("<slug:slug>/", views.purchase_detail, name="detail_slug"),
]
