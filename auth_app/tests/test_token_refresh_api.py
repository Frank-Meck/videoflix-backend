from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


User = get_user_model()


class TokenRefreshApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/token/refresh/"
        self.user = User.objects.create_user(
            email="refresh@example.com",
            password="SecurePass123!",
        )

    def set_refresh_cookie(self, refresh):
        self.client.cookies["refresh_token"] = str(refresh)

    def test_refresh_sets_new_http_only_access_cookie(self):
        refresh = RefreshToken.for_user(self.user)
        self.set_refresh_cookie(refresh)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cookie = response.cookies["access_token"]
        self.assertTrue(cookie["httponly"])
        token = AccessToken(cookie.value)
        self.assertEqual(token["token_type"], "access")
        self.assertEqual(token["user_id"], str(self.user.pk))

    def test_refresh_rejects_missing_cookie(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_invalid_token(self):
        self.client.cookies["refresh_token"] = "invalid-token"
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_expired_token(self):
        refresh = RefreshToken.for_user(self.user)
        refresh.set_exp(lifetime=timedelta(seconds=-1))
        self.set_refresh_cookie(refresh)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_blacklisted_token(self):
        refresh = RefreshToken.for_user(self.user)
        refresh.blacklist()
        self.set_refresh_cookie(refresh)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
