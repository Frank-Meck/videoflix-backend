from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APIClient

from auth_app.utils import encode_user_id, generate_activation_token


User = get_user_model()


class AccountActivationApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="inactive@example.com",
            password="SecurePass123!",
            is_active=False,
        )
        self.uid = encode_user_id(self.user)
        self.token = generate_activation_token(self.user)

    def activation_url(self, uid=None, token=None):
        uid_value = uid if uid is not None else self.uid
        token_value = token if token is not None else self.token
        return f"/api/activate/{uid_value}/{token_value}/"

    def activate(self, uid=None, token=None):
        return self.client.get(self.activation_url(uid, token))

    def test_valid_token_activates_user(self):
        response = self.activate()
        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(self.user.is_active)
        self.assertEqual(
            response.data,
            {"message": "Account successfully activated."},
        )

    def test_invalid_token_is_rejected(self):
        response = self.activate(token="invalid-token")
        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(self.user.is_active)

    def test_invalid_uid_is_rejected(self):
        response = self.activate(uid="not-valid-base64!")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_user_is_rejected(self):
        unknown_uid = urlsafe_base64_encode(force_bytes(999999))
        response = self.activate(uid=unknown_uid)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_activation_token_cannot_be_reused(self):
        first_response = self.activate()
        second_response = self.activate()
        self.assertEqual(first_response.status_code, status.HTTP_200_OK)
        self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
