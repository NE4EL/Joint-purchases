"""Единая проверка владельца до фильтрации, сортировки и пагинации."""

from django.contrib.auth.mixins import LoginRequiredMixin


def can_view_all(user):
    """Явное разрешение менеджера, а не произвольный GET-параметр."""
    return user.has_perm("participations.view_all_participations")


def visible_participations(queryset, user, write=False):
    """Сначала ограничить доступ; дальнейшие фильтры только сужают выборку."""
    manager = can_view_all(user)
    if write:
        manager = manager and user.has_perm(
            "participations.change_participation",
        )
    return queryset if manager else queryset.filter(created_by=user)


class ParticipationAccessMixin(LoginRequiredMixin):
    """Анонимный пользователь направляется на вход, чужой объект даёт 404."""

    def get_queryset(self):
        """Применить владение до get_object и пользовательских фильтров."""
        return visible_participations(
            super().get_queryset(),
            self.request.user,
            write=self.request.resolver_match.url_name == "edit",
        )
