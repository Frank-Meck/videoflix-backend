from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    FRONTEND_URL="http://127.0.0.1:5500",
)
class RegistrationApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/register/"
        self.payload = {
            "email": "new@example.com",
            "password": "SecurePass123!",
            "confirmed_password": "SecurePass123!",
        }

    def post_registration(self, payload=None):
        data = payload if payload is not None else self.payload
        return self.client.post(self.url, data, format="json")

    def test_register_creates_inactive_user_and_returns_response(self):
        response = self.post_registration()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email=self.payload["email"])
        self.assertFalse(user.is_active)
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertEqual(response.data["user"]["email"], user.email)
        self.assertTrue(response.data["token"])

    def test_register_sends_activation_email_with_frontend_link(self):
        response = self.post_registration()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        activation_email = mail.outbox[0]
        self.assertEqual(activation_email.to, [self.payload["email"]])
        self.assertIn("/pages/auth/activate.html?uid=", activation_email.body)
        self.assertIn(response.data["token"], activation_email.body)

    def test_register_rejects_duplicate_email_generically(self):
        User.objects.create_user(
            email=self.payload["email"],
            password="OtherPass123!"
        )
        response = self.post_registration()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 1)
        message = str(response.data).lower()
        self.assertNotIn("already exists", message)
        self.assertNotIn("already registered", message)

    def test_register_rejects_invalid_email(self):
        payload = self.payload.copy()
        payload["email"] = "not-an-email"
        response = self.post_registration(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_mismatched_passwords(self):
        payload = self.payload.copy()
        payload["confirmed_password"] = "DifferentPass123!"
        response = self.post_registration(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_missing_required_fields(self):
        for field in ("email", "password", "confirmed_password"):
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload.pop(field)
                response = self.post_registration(payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_rejects_short_password(self):
        payload = self.payload.copy()
        payload["password"] = "short"
        payload["confirmed_password"] = "short"
        response = self.post_registration(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 0)
