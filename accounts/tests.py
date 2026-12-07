"""ПР14: регистрация, сеансы, профиль и встроенные операции с паролями."""

import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from homepage.models import User as Participant

PASSWORD = "Test-flow_2026!"


class AccountTests(TestCase):
    """Проверить реальные HTTP-запросы к пользовательской подсистеме."""

    @classmethod
    def setUpTestData(cls):
        """Подготовить два независимых аккаунта и профиль владельца."""
        cls.owner = get_user_model().objects.create_user(
            username="owner",
            name="Анна",
            email="anna@example.com",
            password=PASSWORD,
        )
        cls.other = get_user_model().objects.create_user(
            username="other",
            name="Борис",
            email="boris@example.com",
            password=PASSWORD,
        )
        cls.profile = Participant.objects.create(
            account=cls.owner,
            name=cls.owner.name,
            email=cls.owner.email,
        )

    def test_registration_hash_and_reserved_fields(self):
        """Регистрация не выдаёт привилегий и хеширует пароль."""
        response = self.client.post(
            "/accounts/register/",
            {
                "username": "newcomer",
                "name": " Новый   участник ",
                "email": "NEW@example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
                "is_superuser": "on",
                "is_staff": "on",
            },
        )
        self.assertRedirects(response, "/accounts/register/done/")
        user = get_user_model().objects.get(username="newcomer")
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(user.name, "Новый участник")
        self.assertEqual(user.participant_profile.email, "new@example.com")

    def test_registration_invalid_and_duplicate_email(self):
        """Ошибка пароля или повторный email не создаёт аккаунт."""
        data = {
            "username": "new",
            "name": "Новый",
            "email": "ANNA@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        response = self.client.post("/accounts/register/", data)
        self.assertContains(response, "Этот email уже используется")
        response = self.client.post(
            "/accounts/register/",
            {
                **data,
                "email": "new@example.com",
                "password2": "wrong",
            },
        )
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(
            get_user_model().objects.filter(username="new").exists(),
        )

    def test_login_logout_and_safe_next(self):
        """Проверить сессию и безопасный переход после входа."""
        self.client.post(
            "/accounts/login/",
            {
                "username": "owner",
                "password": "wrong",
            },
        )
        self.assertNotIn("_auth_user_id", self.client.session)
        response = self.client.post(
            "/accounts/login/",
            {
                "username": "owner",
                "password": PASSWORD,
                "next": "https://example.net/foreign",
            },
        )
        self.assertRedirects(response, "/participations/")
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            self.owner.pk,
        )
        self.assertEqual(
            self.client.get("/accounts/logout/").status_code,
            405,
        )
        self.client.post("/accounts/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_owner_only_and_sync(self):
        """Нельзя читать или менять чужой профиль либо повысить свои права."""
        self.assertEqual(
            self.client.get("/accounts/profile/").status_code,
            302,
        )
        self.client.force_login(self.owner)
        for suffix in ("", "edit/"):
            self.assertEqual(
                self.client.get(
                    f"/accounts/profile/{self.other.pk}/{suffix}",
                ).status_code,
                404,
            )
        response = self.client.post(
            "/accounts/profile/edit/",
            {
                "name": "Новое имя",
                "email": "updated@example.com",
                "is_superuser": "on",
                "username": "hacked",
            },
        )
        self.assertRedirects(response, "/accounts/profile/")
        self.owner.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.name, "Новое имя")
        self.assertEqual(self.profile.email, self.owner.email)
        self.assertEqual(self.owner.username, "owner")
        self.assertFalse(self.owner.is_superuser)
        self.assertEqual(
            self.client.post(
                f"/accounts/profile/{self.other.pk}/edit/",
                {"name": "Bad", "email": "bad@example.com"},
            ).status_code,
            404,
        )

    def test_change_password_preserves_session(self):
        """Проверить смену пароля и сохранение сессии."""
        self.client.force_login(self.owner)
        response = self.client.post(
            "/accounts/password/change/",
            {
                "old_password": PASSWORD,
                "new_password1": "Another-flow_2026!",
                "new_password2": "Another-flow_2026!",
            },
        )
        self.assertRedirects(response, "/accounts/password/change/done/")
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("Another-flow_2026!"))
        self.assertIn("_auth_user_id", self.client.session)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_reset_password_and_single_use_token(self):
        """Ссылка сброса пароля действует однократно."""
        response = self.client.post(
            "/accounts/password/reset/",
            {
                "email": self.owner.email,
            },
        )
        self.assertRedirects(response, "/accounts/password/reset/done/")
        self.assertEqual(len(mail.outbox), 1)
        path = re.search(
            r"https?://[^/]+(/\S+)",
            mail.outbox[0].body,
        ).group(1)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        reset_path = response.url
        response = self.client.post(
            reset_path,
            {
                "new_password1": "Reset-flow_2026!",
                "new_password2": "Reset-flow_2026!",
            },
        )
        self.assertRedirects(
            response,
            "/accounts/password/reset/complete/",
        )
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("Reset-flow_2026!"))
        self.assertContains(
            self.client.get(path),
            "Ссылка недействительна",
        )

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_unknown_reset_email_does_not_disclose_account(self):
        """Ответ одинаков для неизвестного адреса, письмо не создаётся."""
        response = self.client.post(
            "/accounts/password/reset/",
            {
                "email": "unknown@example.com",
            },
        )
        self.assertRedirects(response, "/accounts/password/reset/done/")
        self.assertEqual(len(mail.outbox), 0)

    def test_file_email_backend(self):
        """Сохранять письмо локально без отправки в сеть."""
        import email
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            with override_settings(
                EMAIL_BACKEND=(
                    "django.core.mail.backends.filebased.EmailBackend"
                ),
                EMAIL_FILE_PATH=directory,
            ):
                self.client.post(
                    "/accounts/password/reset/",
                    {
                        "email": self.owner.email,
                    },
                )
            files = list(Path(directory).glob("*.log"))
            self.assertEqual(len(files), 1)
            message = email.message_from_bytes(files[0].read_bytes())
            body = message.get_payload(decode=True).decode("utf-8")
            self.assertIn("/accounts/password/reset/", body)
