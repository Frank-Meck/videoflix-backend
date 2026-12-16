
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from auth_app.utils import (
    encode_user_id,
    get_active_user_by_email,
)


# =========================================================
# FRONTEND URLS
# =========================================================

def build_activation_url(user, token):
    """
    Build the account activation URL.
    """

    uid = encode_user_id(user)
    query = urlencode({
        "uid": uid,
        "token": token,
    })

    frontend = getattr(
        settings,
        "FRONTEND_URL",
        "http://127.0.0.1:5500",
    ).rstrip("/")

    return (
        f"{frontend}/pages/auth/activate.html?{query}"
    )


def build_password_reset_url(user, token):
    """
    Build the password reset URL.
    """

    uid = encode_user_id(user)
    query = urlencode({
        "uid": uid,
        "token": token,
    })

    frontend = getattr(
        settings,
        "FRONTEND_URL",
        "http://127.0.0.1:5500",
    ).rstrip("/")

    return (
        f"{frontend}/pages/auth/confirm_password.html?{query}"
    )


# =========================================================
# ACTIVATION EMAIL
# =========================================================

def render_activation_email(template_name, context):
    """
    Render an activation email template.
    """

    return render_to_string(template_name, context)


def render_activation_bodies(context):
    """
    Render plain text and HTML activation email bodies.
    """

    text_body = render_activation_email(
        "auth_app/emails/activation_email.txt",
        context,
    )

    html_body = render_activation_email(
        "auth_app/emails/activation_email.html",
        context,
    )

    return text_body, html_body


def build_activation_email(user, activation_url):
    """
    Build the account activation email.
    """

    context = {
        "user": user,
        "activation_url": activation_url,
    }

    text_body, html_body = render_activation_bodies(
        context
    )

    email = EmailMultiAlternatives(
        subject="Activate your Videoflix account",
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    email.attach_alternative(
        html_body,
        "text/html",
    )

    return email


def send_activation_email(user, activation_url):
    """
    Send the account activation email.
    """

    email = build_activation_email(
        user,
        activation_url,
    )

    return email.send(fail_silently=False)


# =========================================================
# PASSWORD RESET EMAIL
# =========================================================

def build_password_reset_email(user, reset_url):
    """
    Build the password reset email.
    """

    body = (
        "You requested a password reset for your "
        "Videoflix account.\n\n"
        f"Reset your password using this link:\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can ignore this email."
    )

    return EmailMultiAlternatives(
        subject="Reset your Videoflix password",
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )


def send_password_reset_email(user, reset_url):
    """
    Send the password reset email.
    """

    email = build_password_reset_email(
        user,
        reset_url,
    )

    return email.send(fail_silently=False)


def send_password_reset_for_email(email):
    """
    Generate a password reset token and send the email.

    Inactive or unknown users do not receive a reset email.
    """

    user = get_active_user_by_email(email)

    if user is None:
        return

    token = default_token_generator.make_token(user)

    reset_url = build_password_reset_url(
        user,
        token,
    )

    return send_password_reset_email(
        user,
        reset_url,
    )
