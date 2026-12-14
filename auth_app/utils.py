from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import (
    PasswordResetTokenGenerator,
    default_token_generator,
)
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)
from rest_framework_simplejwt.settings import api_settings


class ActivationTokenGenerator(PasswordResetTokenGenerator):

    def _make_hash_value(self, user, timestamp):
        value = super()._make_hash_value(user, timestamp)
        return f"{value}{user.is_active}"


activation_token_generator = ActivationTokenGenerator()


def encode_user_id(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def generate_activation_token(user):
    return activation_token_generator.make_token(user)


def get_inactive_user(uidb64):
    user_model = get_user_model()
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return user_model.objects.get(pk=user_id, is_active=False)
    except (TypeError, ValueError, OverflowError, user_model.DoesNotExist):
        return None


def activate_user(uidb64, token):
    user = get_inactive_user(uidb64)
    if user is None or not activation_token_generator.check_token(user, token):
        return None
    user.is_active = True
    user.save(update_fields=["is_active"])
    return user


def build_activation_url(user, token):
    uid = encode_user_id(user)
    query = urlencode({"uid": uid, "token": token})
    frontend = getattr(settings, "FRONTEND_URL", "http://127.0.0.1:5500")
    return f"{frontend.rstrip('/')}/pages/auth/activate.html?{query}"


def render_activation_email(template_name, context):
    return render_to_string(template_name, context)


def render_activation_bodies(context):
    text_body = render_activation_email(
        "auth_app/emails/activation_email.txt", context
    )
    html_body = render_activation_email(
        "auth_app/emails/activation_email.html", context
    )
    return text_body, html_body


def build_activation_email(user, activation_url):
    context = {"user": user, "activation_url": activation_url}
    text_body, html_body = render_activation_bodies(context)
    email = EmailMultiAlternatives(
        "Activate your Videoflix account",
        text_body,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
    email.attach_alternative(html_body, "text/html")
    return email


def send_activation_email(user, activation_url):
    build_activation_email(user, activation_url).send()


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


def get_active_user_by_email(email):
    user_model = get_user_model()
    return user_model.objects.filter(
        email__iexact=email,
        is_active=True,
    ).first()


def build_password_reset_url(user, token):
    uid = encode_user_id(user)
    query = urlencode({"uid": uid, "token": token})
    frontend = getattr(settings, "FRONTEND_URL", "http://127.0.0.1:5500")
    return f"{frontend.rstrip('/')}/pages/auth/confirm_password.html?{query}"


def build_password_reset_email(user, reset_url):
    body = (
        "You requested a password reset for your Videoflix account.\n\n"
        f"Reset your password using this link:\n{reset_url}\n\n"
        "If you did not request this, you can ignore this email."
    )
    return EmailMultiAlternatives(
        "Reset your Videoflix password",
        body,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )


def send_password_reset_email(user, reset_url):
    build_password_reset_email(user, reset_url).send()


def send_password_reset_for_email(email):
    user = get_active_user_by_email(email)
    if user is None:
        return
    token = default_token_generator.make_token(user)
    reset_url = build_password_reset_url(user, token)
    send_password_reset_email(user, reset_url)

def get_active_user(uidb64):
    user_model = get_user_model()
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return user_model.objects.get(pk=user_id, is_active=True)
    except (TypeError, ValueError, OverflowError, user_model.DoesNotExist):
        return None