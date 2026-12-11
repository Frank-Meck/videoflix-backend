from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


class ActivationTokenGenerator(PasswordResetTokenGenerator):

    def _make_hash_value(self, user, timestamp):
        value = super()._make_hash_value(user, timestamp)
        return f"{value}{user.is_active}"


activation_token_generator = ActivationTokenGenerator()


def encode_user_id(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def generate_activation_token(user):
    return activation_token_generator.make_token(user)


def build_activation_url(user, token):
    uid = encode_user_id(user)
    query = urlencode({"uid": uid, "token": token})
    frontend = getattr(settings, "FRONTEND_URL", "http://127.0.0.1:5500")
    return f"{frontend.rstrip('/')}/pages/auth/activate.html?{query}"


def render_activation_email(template_name, context):
    return render_to_string(template_name, context)


def build_activation_email(user, activation_url):
    context = {"user": user, "activation_url": activation_url}
    text_body = render_activation_email("auth_app/emails/activation_email.txt", context)
    html_body = render_activation_email("auth_app/emails/activation_email.html", context)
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