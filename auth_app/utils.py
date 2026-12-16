
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)

from rest_framework_simplejwt.settings import api_settings


# =========================================================
# ACTIVATION TOKEN
# =========================================================

class ActivationTokenGenerator(PasswordResetTokenGenerator):

    def _make_hash_value(self, user, timestamp):
        value = super()._make_hash_value(user, timestamp)
        return f"{value}{user.is_active}"


activation_token_generator = ActivationTokenGenerator()


# =========================================================
# USER ID ENCODING
# =========================================================

def encode_user_id(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


# =========================================================
# ACCOUNT ACTIVATION
# =========================================================

def generate_activation_token(user):
    return activation_token_generator.make_token(user)


def get_inactive_user(uidb64):
    user_model = get_user_model()

    try:
        user_id = force_str(
            urlsafe_base64_decode(uidb64)
        )

        return user_model.objects.get(
            pk=user_id,
            is_active=False,
        )

    except (
        TypeError,
        ValueError,
        OverflowError,
        user_model.DoesNotExist,
    ):
        return None


def activate_user(uidb64, token):
    user = get_inactive_user(uidb64)

    if (
        user is None
        or not activation_token_generator.check_token(user, token)
    ):
        return None

    user.is_active = True
    user.save(update_fields=["is_active"])

    return user


# =========================================================
# AUTHENTICATION COOKIES
# =========================================================

def set_auth_cookie(response, name, token, lifetime):
    response.set_cookie(
        name,
        str(token),
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax" if settings.DEBUG else "None",
    )


def set_auth_cookies(response, refresh):
    set_auth_cookie(
        response,
        "access_token",
        refresh.access_token,
        api_settings.ACCESS_TOKEN_LIFETIME,
    )

    set_auth_cookie(
        response,
        "refresh_token",
        refresh,
        api_settings.REFRESH_TOKEN_LIFETIME,
    )


def set_access_token_cookie(response, refresh):
    set_auth_cookie(
        response,
        "access_token",
        refresh.access_token,
        api_settings.ACCESS_TOKEN_LIFETIME,
    )


def clear_auth_cookies(response):
    for name in ("access_token", "refresh_token"):
        response.set_cookie(
            name,
            "",
            max_age=0,
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax" if settings.DEBUG else "None",
        )


# =========================================================
# USER LOOKUP
# =========================================================

def get_active_user_by_email(email):
    user_model = get_user_model()

    return user_model.objects.filter(
        email__iexact=email,
        is_active=True,
    ).first()


def get_active_user(uidb64):
    user_model = get_user_model()

    try:
        user_id = force_str(
            urlsafe_base64_decode(uidb64)
        )

        return user_model.objects.get(
            pk=user_id,
            is_active=True,
        )

    except (
        TypeError,
        ValueError,
        OverflowError,
        user_model.DoesNotExist,
    ):
        return None
