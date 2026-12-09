
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from auth_app.admin import CustomUserChangeForm
from auth_app.admin import CustomUserCreationForm


User = get_user_model()


class CustomUserAdminTests(TestCase):

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            email="admin@example.com",
            username="admin",
            password="AdminPassword123!"
        )

    def test_custom_user_is_registered(self):
        self.assertIn(User, admin.site._registry)

    def test_creation_form_without_username(self):
        form = CustomUserCreationForm(data={
            "email": "new@example.com",
            "username": "",
            "password1": "StrongPassword!837",
            "password2": "StrongPassword!837",
        })

        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertIsNone(user.username)
        self.assertTrue(
            user.check_password("StrongPassword!837")
        )

    def test_creation_form_with_username(self):
        form = CustomUserCreationForm(data={
            "email": "new@example.com",
            "username": "newuser",
            "password1": "StrongPassword!837",
            "password2": "StrongPassword!837",
        })

        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertEqual(user.username, "newuser")

    def test_creation_form_rejects_password_mismatch(self):
        form = CustomUserCreationForm(data={
            "email": "new@example.com",
            "username": "",
            "password1": "StrongPassword!837",
            "password2": "DifferentPassword!837",
        })

        self.assertFalse(form.is_valid())

    def test_change_form_contains_required_fields(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="UserPassword123!"
        )

        form = CustomUserChangeForm(instance=user)

        self.assertIn("email", form.fields)
        self.assertIn("username", form.fields)

    def test_admin_changelist_is_accessible(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("admin:auth_app_customuser_changelist")
        )

        self.assertEqual(response.status_code, 200)

    def test_admin_add_page_is_accessible(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("admin:auth_app_customuser_add")
        )

        self.assertEqual(response.status_code, 200)


    def test_change_form_cleans_empty_username(self):
        form = CustomUserChangeForm()
        form.cleaned_data = {"username": ""}

        self.assertIsNone(form.clean_username())

    def test_change_form_strips_username(self):
        form = CustomUserChangeForm()
        form.cleaned_data = {"username": "  editor  "}

        self.assertEqual(form.clean_username(), "editor")
