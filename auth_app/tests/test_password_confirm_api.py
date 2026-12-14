from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from auth_app.utils import encode_user_id


User = get_user_model()


class PasswordResetConfirmApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="confirm@example.com",
            password="SecurePass123!",
        )
        self.uid = encode_user_id(self.user)
        self.token = default_token_generator.make_token(self.user)
        self.payload = {
            "new_password": "NewSecurePass456!",
            "confirm_password": "NewSecurePass456!",
        }

    def confirm_password(self, payload=None, uid=None, token=None):
        uid_value = uid if uid is not None else self.uid
        token_value = token if token is not None else self.token
        url = f"/api/password_confirm/{uid_value}/{token_value}/"
        data = payload if payload is not None else self.payload
        return self.client.post(url, data, format="json")

    def test_valid_token_changes_password(self):
        response = self.confirm_password()
        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(self.user.check_password("NewSecurePass456!"))
        self.assertFalse(self.user.check_password("SecurePass123!"))

    def test_password_reset_token_cannot_be_reused(self):
        first = self.confirm_password()
        second = self.confirm_password()
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_token_is_rejected(self):
        response = self.confirm_password(token="invalid-token")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_uid_is_rejected(self):
        response = self.confirm_password(uid="invalid-uid")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mismatched_passwords_are_rejected(self):
        payload = self.payload.copy()
        payload["confirm_password"] = "DifferentPass456!"
        response = self.confirm_password(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_is_rejected(self):
        payload = self.payload.copy()
        payload["new_password"] = "short"
        payload["confirm_password"] = "short"
        response = self.confirm_password(payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_password_field_is_rejected(self):
        response = self.confirm_password(
            {"new_password": "NewSecurePass456!"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_is_rejected(self):
        user = User.objects.create_user(
            email="inactive-confirm@example.com",
            password="SecurePass123!",
            is_active=False,
        )
        uid = encode_user_id(user)
        token = default_token_generator.make_token(user)
        response = self.confirm_password(uid=uid, token=token)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)