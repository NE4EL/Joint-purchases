"""Проверки ORM, пользовательских сценариев, миграции данных и SQL."""

from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from homepage.models import User
from participations.models import Participation
from purchases.forms import PurchaseForm
from purchases.models import Purchase


class ORMTests(TestCase):
    """Проверить сценарии сайта и ограничения данных."""

    @classmethod
    def setUpTestData(cls):
        """Создать связанный набор данных для тестов."""
        cls.user = User.objects.create(name="Анна", email="anna@example.com")
        cls.purchase = Purchase.objects.create(
            product="Кофе",
            price="1200.50",
            min_participants=1,
            max_participants=1,
        )
        cls.empty = Purchase.objects.create(
            product="Масло",
            price="3500",
            min_participants=1,
            max_participants=3,
        )
        cls.item = Participation.objects.create(
            purchase=cls.purchase,
            user=cls.user,
        )

    def test_crud_and_money(self):
        """Проверить crud and money."""
        self.purchase.refresh_from_db()
        self.assertEqual(self.purchase.price, Decimal("1200.50"))
        self.purchase.price = Decimal("1250.01")
        self.purchase.save()
        self.assertEqual(
            Purchase.objects.get(pk=self.purchase.pk).price,
            Decimal("1250.01"),
        )
        pk = self.empty.pk
        self.empty.delete()
        self.assertFalse(Purchase.objects.filter(pk=pk).exists())

    def test_availability_ignores_cancelled(self):
        """Проверить availability ignores cancelled."""
        self.assertNotIn(self.purchase, Purchase.objects.available())
        Participation.objects.filter(pk=self.item.pk).update(is_cancelled=True)
        self.assertIn(self.purchase, Purchase.objects.available())
        self.assertEqual(Participation.objects.active().count(), 0)
        self.assertEqual(Participation.objects.cancelled().count(), 1)

    def test_zero_participations_and_statistics(self):
        """Проверить zero participations and statistics."""
        rows = {p.pk: p for p in Purchase.objects.with_participants()}
        self.assertEqual(rows[self.empty.pk].participants_count, 0)
        self.assertEqual(rows[self.empty.pk].free_slots, 3)
        response = self.client.get("/participations/statistics/")
        self.assertEqual(response.context["empty"], 1)
        self.assertEqual(response.context["reached"], 1)
        self.assertEqual(response.context["active_users"], 1)

    def test_foreign_keys_protected(self):
        """Проверить foreign keys protected."""
        with self.assertRaises(ProtectedError):
            self.purchase.delete()
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_model_form_limits(self):
        """Проверить model form limits."""
        form = PurchaseForm(
            data={
                "product": "Товар",
                "price": "100",
                "min_participants": 5,
                "max_participants": 2,
            },
        )
        self.assertFalse(form.is_valid())
        self.user.email = "bad-email"
        with self.assertRaises(ValidationError):
            self.user.full_clean()

    def test_pages_and_missing_objects(self):
        """Проверить pages and missing objects."""
        for url in (
            "/",
            "/purchases/",
            "/purchases/add/",
            "/purchases/search/",
            "/participations/",
            "/participations/statistics/",
            f"/purchases/{self.purchase.pk}/",
            f"/participations/{self.item.pk}/",
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        for url in ("/purchases/9999/", "/participations/9999/"):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_budget_and_invalid_input(self):
        """Проверить budget and invalid input."""
        response = self.client.get(
            "/purchases/search/", {"max_price": "1200.50"},
        )
        self.assertEqual(list(response.context["purchases"]), [self.purchase])
        for raw in ("NaN", "Infinity", "-1", "abc", "1e100"):
            response = self.client.get(
                "/purchases/search/", {"max_price": raw},
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["error"])

    def test_add_purchase_and_database_error(self):
        """Проверить add purchase and database error."""
        data = {
            "product": "Новая",
            "price": "10.01",
            "min_participants": 1,
            "max_participants": 5,
        }
        self.assertEqual(
            self.client.post("/purchases/add/", data).status_code, 302,
        )
        self.assertTrue(Purchase.objects.filter(product="Новая").exists())
        with patch(
            "purchases.forms.PurchaseForm.save",
            side_effect=DatabaseError("test"),
        ):
            response = self.client.post("/purchases/add/", data)
        self.assertContains(response, "Не удалось сохранить")

    def test_filter_search_sort_pagination(self):
        """Проверить filter search sort pagination."""
        Participation.objects.bulk_create(
            [
                Participation(purchase=self.empty, user=self.user)
                for _ in range(12)
            ],
        )
        response = self.client.get(
            "/participations/",
            {
                "q": "anna@example",
                "status": "active",
                "sort": "-id",
                "purchase": self.empty.pk,
                "page": 2,
            },
        )
        page = response.context["page_obj"]
        self.assertEqual(page.paginator.count, 12)
        self.assertEqual(len(page), 2)
        self.assertContains(response, "status=active")
        self.assertContains(response, "sort=-id")
        for params in (
            {"page": "oops", "sort": "DROP TABLE"},
            {"page": -1},
            {"purchase": "9" * 100},
        ):
            self.assertEqual(
                self.client.get(
                    "/participations/",
                    params,
                ).status_code,
                200,
            )

    def test_no_n_plus_one(self):
        """Проверить no n plus one."""
        Participation.objects.bulk_create(
            [
                Participation(purchase=self.empty, user=self.user)
                for _ in range(10)
            ],
        )
        with self.assertNumQueries(1):
            names = [
                (p.user.name, p.purchase.product)
                for p in Participation.objects.with_related()
            ]
        self.assertEqual(len(names), 11)
        with self.assertNumQueries(23):
            [
                (p.user.name, p.purchase.product)
                for p in Participation.objects.all()
            ]

    def test_empty_statistics(self):
        """Проверить empty statistics."""
        Participation.objects.all().delete()
        Purchase.objects.all().delete()
        response = self.client.get("/participations/statistics/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["available"], 0)
        self.assertIsNone(response.context["prices"]["minimum"])
