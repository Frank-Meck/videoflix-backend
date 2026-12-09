
from django.contrib.auth import get_user_model
from django.test import TestCase


User = get_user_model()


class CustomUserManagerTests(TestCase):

    def test_create_user_requires_email(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="Test123!")

    def test_create_user_normalizes_email(self):
        user = User.objects.create_user(
            email=" Test@Example.COM ",
            password="Test123!"
        )
        self.assertEqual(user.email, "test@example.com")

    def test_create_user_hashes_password(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="Test123!"
        )
        self.assertTrue(user.check_password("Test123!"))

    def test_create_user_without_username(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="Test123!"
        )
        self.assertIsNone(user.username)

    def test_username_field_is_optional_and_unique(self):
        field = User._meta.get_field("username")
        self.assertTrue(field.null)
        self.assertTrue(field.blank)
        self.assertTrue(field.unique)

    def test_create_user_with_username(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="Test123!",
            username="videoflix_user"
        )
        self.assertEqual(user.username, "videoflix_user")

    def test_create_superuser_with_username(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="Admin123!",
            username="admin"
        )
        self.assertEqual(user.username, "admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_create_superuser_requires_staff(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com",
                password="Admin123!",
                is_staff=False
            )

    def test_create_superuser_requires_superuser(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com",
                password="Admin123!",
                is_superuser=False
            )

