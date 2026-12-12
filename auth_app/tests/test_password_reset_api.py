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
class PasswordResetApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/password_reset/"
        self.user = User.objects.create_user(
            email="reset@example.com",
            password="SecurePass123!",
        )

    def post_reset(self, email=None):
        data = {} if email is None else {"email": email}
        return self.client.post(self.url, data, format="json")

    def test_registered_email_sends_reset_link(self):
        response = self.post_reset(self.user.email)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("detail", response.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        self.assertIn("confirm_password.html?uid=", mail.outbox[0].body)
        self.assertIn("token=", mail.outbox[0].body)

    def test_unknown_email_returns_same_generic_response(self):
        known = self.post_reset(self.user.email)
        mail.outbox.clear()
        unknown = self.post_reset("unknown@example.com")
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(known.data, unknown.data)
        self.assertEqual(len(mail.outbox), 0)

    def test_inactive_user_receives_no_reset_email(self):
        user = User.objects.create_user(
            email="inactive@example.com",
            password="SecurePass123!",
            is_active=False,
        )
        response = self.post_reset(user.email)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_email_is_rejected(self):
        response = self.post_reset("not-an-email")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_email_is_rejected(self):
        response = self.post_reset()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)