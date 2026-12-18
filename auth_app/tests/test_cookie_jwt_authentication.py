
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.authentication import CookieJWTAuthentication


User = get_user_model()


class CookieJWTAuthenticationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="cookie@example.com",
            password="SecurePass123!",
        )
        self.factory = RequestFactory()
        self.authentication = CookieJWTAuthentication()

    def make_request(self, token):
        return self.factory.get(
            "/",
            HTTP_COOKIE=f"access_token={token}",
        )

    def test_returns_none_without_access_cookie(self):
        request = self.factory.get("/")
        self.assertIsNone(self.authentication.authenticate(request))

    def test_authenticates_valid_access_cookie(self):
        token = str(RefreshToken.for_user(self.user).access_token)
        user, validated_token = self.authentication.authenticate(
            self.make_request(token)
        )
        self.assertEqual(user, self.user)
        self.assertEqual(validated_token["token_type"], "access")

    def test_rejects_invalid_token(self):
        with self.assertRaises(AuthenticationFailed):
            self.authentication.authenticate(
                self.make_request("invalid-token")
            )

    def test_rejects_expired_token(self):
        token = RefreshToken.for_user(self.user).access_token
        token.set_exp(lifetime=timedelta(seconds=-1))
        with self.assertRaises(AuthenticationFailed):
            self.authentication.authenticate(self.make_request(str(token)))

    def test_rejects_inactive_user(self):
        token = str(RefreshToken.for_user(self.user).access_token)
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        with self.assertRaises(AuthenticationFailed):
            self.authentication.authenticate(self.make_request(token))

    def test_rejects_token_for_deleted_user(self):
        token = str(RefreshToken.for_user(self.user).access_token)
        self.user.delete()
        with self.assertRaises(AuthenticationFailed):
            self.authentication.authenticate(self.make_request(token))
