from django.contrib.auth import get_user_model
from django.template import response
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken


User = get_user_model()


class LogoutApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/logout/"
        self.user = User.objects.create_user(
            email="logout@example.com",
            password="SecurePass123!",
        )

    def set_refresh_cookie(self, refresh):
        self.client.cookies["refresh_token"] = str(refresh)

    def test_logout_blacklists_refresh_token_and_clears_cookies(self):
        refresh = RefreshToken.for_user(self.user)
        self.set_refresh_cookie(refresh)
        self.client.cookies["access_token"] = "access-token"
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=refresh["jti"]
            ).exists()
        )
        self.assertEqual(response.cookies["access_token"]["max-age"], 0)
        self.assertEqual(response.cookies["refresh_token"]["max-age"], 0)

    def test_logout_rejects_missing_refresh_cookie(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_rejects_invalid_refresh_cookie(self):
        self.client.cookies["refresh_token"] = "invalid-token"
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_rejects_blacklisted_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        refresh.blacklist()
        self.set_refresh_cookie(refresh)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
