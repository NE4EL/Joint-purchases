"""View-функции главной страницы и страницы ошибки 404."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from .mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    """Главная страница проекта на TemplateView."""

    template_name = "homepage/index.html"
    title = "Главная — Совместные покупки"


def page_not_found(request: HttpRequest, exception) -> HttpResponse:
    """Собственная страница ошибки 404."""
    return render(request, "404.html", status=404)


def permission_denied(request, exception):
    """Показать собственную страницу отказа в доступе."""
    return render(request, "403.html", status=403)


def server_error(request):
    """Страница 500 не запрашивает БД через контекстные процессоры."""
    from django.template.loader import get_template
    return HttpResponse(get_template("500.html").render({}), status=500)
