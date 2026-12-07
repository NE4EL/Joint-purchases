"""Общий контекст и совместимая пагинация классовых представлений."""

from django.core.paginator import Paginator


class DataMixin:
    """Заголовок страницы и общий размер страницы для CBV."""

    title = "Совместные покупки"
    paginate_by = 10

    def get_context_data(self, **kwargs):
        """Дополнить контекст родительских generic-представлений."""
        context = super().get_context_data(**kwargs)
        context["title"] = self.title
        return context

    def paginate_queryset(self, queryset, page_size):
        """Сохранить поведение ПР11 для нечисловых и крайних страниц."""
        paginator = Paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get("page"))
        return paginator, page, page.object_list, page.has_other_pages()
