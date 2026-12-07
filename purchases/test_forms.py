"""Проверка ModelForm покупки, пользовательской валидации и изображений."""

import io
import tempfile
from pathlib import Path

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from .forms import PurchaseForm
from .models import Purchase


def image_file(name="product.png"):
    """Создать настоящий PNG для проверки загрузки."""
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), "green").save(buffer, format="PNG")
    return SimpleUploadedFile(
        name, buffer.getvalue(), content_type="image/png",
    )


class PurchaseFormTests(TestCase):
    """Проверить ошибки, CSRF, создание, редактирование и media-хранилище."""

    def setUp(self):
        """Подготовить минимально допустимые данные покупки."""
        from django.contrib.auth import get_user_model
        self.account = get_user_model().objects.create_superuser(
            username="purchase_editor",
        )
        self.client.force_login(self.account)
        self.data = {"product": "  Набор   чая  ", "price": "100.01",
                     "min_participants": 1, "max_participants": 2}

    def test_normalization_and_cross_field_validation(self):
        """Убирать лишние пробелы, проверять название и соотношение лимитов."""
        form = PurchaseForm(self.data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["product"], "Набор чая")
        for changes in ({"product": "Я"}, {"max_participants": 0},
                        {"min_participants": 3}, {"price": "NaN"}):
            form = PurchaseForm({**self.data, **changes})
            self.assertFalse(form.is_valid())
        response = self.client.post("/purchases/add/", {})
        self.assertTrue(response.context["form"].is_bound)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Purchase.objects.count(), 0)

    def test_upload_replace_clear_and_invalid_file(self):
        """Хранить изображения в MEDIA_ROOT; отклонять повреждённые файлы."""
        with tempfile.TemporaryDirectory() as directory:
            with override_settings(MEDIA_ROOT=directory):
                response = self.client.post("/purchases/add/", {
                    **self.data, "image": image_file(),
                })
                self.assertEqual(response.status_code, 302)
                obj = Purchase.objects.get()
                self.assertTrue(Path(obj.image.path).is_file())
                self.assertContains(self.client.get(obj.get_absolute_url()),
                                    obj.image.url)
                url = f"/purchases/{obj.pk}/edit/"
                original_slug, old_image = obj.slug, obj.image.name
                response = self.client.post(url, {
                    **self.data, "product": "Другой набор",
                    "image": image_file("replacement.png"),
                })
                self.assertEqual(response.status_code, 302)
                obj.refresh_from_db()
                self.assertEqual(obj.slug, original_slug)
                self.assertNotEqual(obj.image.name, old_image)
                invalid = SimpleUploadedFile("bad.png", b"not an image")
                response = self.client.post(url, {
                    **self.data, "image": invalid,
                })
                self.assertTrue(response.context["form"].errors.get("image"))
                self.client.post(url, {**self.data, "image-clear": "on"})
                obj.refresh_from_db()
                self.assertFalse(obj.image)
                self.assertEqual(Purchase.objects.count(), 1)

    def test_purchase_csrf(self):
        """Создание защищено токеном, GET-форма сама не записывает данные."""
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.account)
        self.assertEqual(client.post(
            "/purchases/add/", self.data,
        ).status_code, 403)
        client.get("/purchases/add/")
        self.assertEqual(Purchase.objects.count(), 0)
        response = client.post("/purchases/add/", {
            **self.data,
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })
        self.assertEqual(response.status_code, 302)

    def test_admin_image_upload_and_replacement(self):
        """Admin сохраняет изображение, сайт показывает замену."""
        from django.contrib.auth import get_user_model

        admin = get_user_model().objects.create_superuser(username="admin")
        self.client.force_login(admin)
        with tempfile.TemporaryDirectory() as directory:
            with override_settings(MEDIA_ROOT=directory):
                management = {
                    "participations-TOTAL_FORMS": "0",
                    "participations-INITIAL_FORMS": "0",
                    "participations-MIN_NUM_FORMS": "0",
                    "participations-MAX_NUM_FORMS": "1000",
                }
                response = self.client.post("/admin/purchases/purchase/add/", {
                    **self.data, **management, "image": image_file(),
                    "_save": "Сохранить",
                })
                self.assertEqual(response.status_code, 302)
                obj = Purchase.objects.get()
                original = obj.image.name
                self.assertTrue(Path(obj.image.path).is_file())
                response = self.client.post(
                    f"/admin/purchases/purchase/{obj.pk}/change/", {
                        **self.data, **management,
                        "image": image_file("admin-replacement.png"),
                        "_save": "Сохранить",
                    },
                )
                self.assertEqual(response.status_code, 302)
                obj.refresh_from_db()
                self.assertNotEqual(obj.image.name, original)
                self.assertContains(self.client.get(obj.get_absolute_url()),
                                    obj.image.url)
