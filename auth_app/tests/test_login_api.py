from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


User = get_user_model()


class LoginApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/login/"
        self.password = "SecurePass123!"
        self.user = self.create_user("active@example.com")
        self.inactive_user = self.create_user("inactive@example.com", False)
        self.payload = {
            "email": self.user.email,
            "password": self.password,
        }

    def create_user(self, email, is_active=True):
        return User.objects.create_user(
            email,
            self.password,
            is_active=is_active,
        )

    def post_login(self, payload=None):
        data = payload if payload is not None else self.payload
        return self.client.post(self.url, data, format="json")

    def test_login_sets_http_only_jwt_cookies(self):
        response = self.post_login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access = response.cookies["access_token"]
        refresh = response.cookies["refresh_token"]
        self.assertTrue(access["httponly"])
        self.assertTrue(refresh["httponly"])
        self.assertEqual(AccessToken(access.value)["token_type"], "access")
        self.assertEqual(RefreshToken(refresh.value)["token_type"], "refresh")

    def test_login_rejects_wrong_password_generically(self):
        payload = self.payload.copy()
        payload["password"] = "WrongPass123!"
        response = self.post_login(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["non_field_errors"],
            ["Invalid email or password."],
        )

    def test_login_rejects_inactive_user_generically(self):
        payload = {
            "email": self.inactive_user.email,
            "password": self.password,
        }
        response = self.post_login(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["non_field_errors"],
            ["Invalid email or password."],
        )

    def test_login_rejects_unknown_email_generically(self):
        payload = {
            "email": "unknown@example.com",
            "password": self.password,
        }
        response = self.post_login(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["non_field_errors"],
            ["Invalid email or password."],
        )

    def test_login_rejects_missing_password(self):
        response = self.post_login({"email": self.user.email})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
