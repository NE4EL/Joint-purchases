"""Проверка форм ПР11: фильтрация, CRUD, вместимость и CSRF."""

from django.test import Client, TestCase

from homepage.models import User
from purchases.models import Purchase
from .forms import ParticipationFilterForm
from .models import Participation


class ParticipationFormTests(TestCase):
    """Сценарии пользовательского сайта с реальной валидацией ModelForm."""

    @classmethod
    def setUpTestData(cls):
        """Создать заполненную покупку, свободную и двух пользователей."""
        cls.user = User.objects.create(name="Анна", email="anna@example.com")
        cls.other = User.objects.create(
            name="Борис", email="boris@example.com",
        )
        cls.full = Purchase.objects.create(
            product="Кофе", price=100, min_participants=1, max_participants=1,
        )
        cls.free = Purchase.objects.create(
            product="Чай", price=200, min_participants=1, max_participants=10,
        )
        cls.item = Participation.objects.create(
            user=cls.user, purchase=cls.full,
        )

    def setUp(self):
        """Проверять прежние формы под учётной записью менеджера."""
        from django.contrib.auth import get_user_model
        self.account = get_user_model().objects.create_superuser(
            username="forms_admin",
        )
        self.other.account = self.account
        self.other.save()
        self.client.force_login(self.account)

    def test_typed_filters_and_invalid_values(self):
        """Очищать GET-параметры и отклонять неподходящие значения."""
        form = ParticipationFilterForm({
            "purchase": self.full.pk, "user": self.user.pk, "q": "  Анна  ",
        })
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["purchase"], self.full)
        self.assertEqual(form.cleaned_data["q"], "Анна")
        response = self.client.get("/participations/", {
            "purchase": self.full.pk, "user": self.other.pk,
        })
        self.assertEqual(response.context["page_obj"].paginator.count, 0)
        for data in ({"purchase": "bad"}, {"user": 99999},
                     {"status": "bad"}, {"sort": "bad"}):
            response = self.client.get("/participations/", data)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["filter_form"].errors)
            self.assertEqual(response.context["page_obj"].paginator.count, 0)
        self.assertFalse(self.client.get(
            "/participations/",
        ).context["filter_form"].is_bound)

    def test_create_and_ignore_protected_fields(self):
        """Создать запись, не принимая из POST произвольный статус и ID."""
        response = self.client.post("/participations/add/", {
            "purchase": self.free.pk, "user": self.other.pk,
            "status": "cancelled", "quantity234": 999, "id": self.item.pk,
        })
        self.assertEqual(response.status_code, 302)
        new = Participation.objects.latest("pk")
        self.assertEqual(new.status, Participation.Status.ACTIVE)
        self.assertEqual(new.quantity234, 1)
        self.assertEqual(Participation.objects.count(), 2)
        self.assertRedirects(response, f"/participations/{new.pk}/")

    def test_capacity_and_retained_form_values(self):
        """Заполненная покупка не принимает новое активное участие."""
        response = self.client.post("/participations/add/", {
            "purchase": self.full.pk, "user": self.other.pk,
        })
        self.assertContains(response, "В покупке нет мест")
        self.assertEqual(Participation.objects.count(), 1)
        form = response.context["form"]
        self.assertEqual(str(form["purchase"].value()), str(self.full.pk))
        self.assertTrue(form.is_bound)

    def test_edit_excludes_self_and_retains_identity(self):
        """Своя запись не блокирует сохранение в заполненной покупке."""
        response = self.client.post(f"/participations/{self.item.pk}/edit/", {
            "purchase": self.full.pk, "user": self.other.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.user, self.user)
        self.assertEqual(Participation.objects.count(), 1)

    def test_edit_conflict_and_cancelled_state(self):
        """Проверить конфликт покупки и сохранение cancelled."""
        another = Participation.objects.create(
            purchase=self.free, user=self.other,
        )
        url = f"/participations/{another.pk}/edit/"
        data = {"purchase": self.full.pk, "user": self.other.pk}
        response = self.client.post(url, data)
        self.assertContains(response, "В покупке нет мест")
        another.refresh_from_db()
        self.assertEqual(another.purchase_id, self.free.pk)
        another.status = Participation.Status.CANCELLED
        another.save()
        self.assertEqual(self.client.post(url, data).status_code, 302)
        another.refresh_from_db()
        self.assertEqual(another.status, Participation.Status.CANCELLED)

    def test_cancel_post_only_csrf_and_availability(self):
        """GET не отменяет; POST защищён токеном и сохраняет историю."""
        url = f"/participations/{self.item.pk}/cancel/"
        self.assertEqual(self.client.get(url).status_code, 405)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.account)
        self.assertEqual(protected.post(url).status_code, 403)
        protected.get(f"/participations/{self.item.pk}/")
        token = protected.cookies["csrftoken"].value
        self.assertEqual(protected.post(url, {
            "csrfmiddlewaretoken": token,
        }).status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Participation.Status.CANCELLED)
        self.assertEqual(Participation.objects.count(), 1)
        self.assertIn(self.full, Purchase.objects.available())
        self.item.status = Participation.Status.COMPLETED
        self.item.save()
        self.client.post(url)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Participation.Status.COMPLETED)

    def test_missing_and_empty_post(self):
        """Пустой POST остаётся связанной формой, неизвестный ID даёт 404."""
        response = self.client.post("/participations/add/", {})
        self.assertTrue(response.context["form"].is_bound)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Participation.objects.count(), 1)
        for url in ("/participations/99999/edit/", "/purchases/99999/edit/"):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(
            "/participations/99999/cancel/",
        ).status_code, 404)
