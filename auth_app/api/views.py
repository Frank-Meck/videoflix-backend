
from django.contrib.auth.tokens import default_token_generator

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.emails import (
    build_activation_url,
    send_activation_email,
    send_password_reset_for_email,
)

from auth_app.utils import (
    activate_user,
    clear_auth_cookies,
    generate_activation_token,
    get_active_user,
    set_access_token_cookie,
    set_auth_cookies,
)

from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegistrationSerializer,
    TokenRefreshSerializer,
)


# =========================================================
# RESPONSE MESSAGES
# =========================================================

INVALID_PASSWORD_RESET_RESPONSE = {
    "detail": "Invalid or expired reset link."
}

PASSWORD_RESET_SUCCESS_RESPONSE = {
    "detail": "Password successfully reset."
}


# =========================================================
# PASSWORD RESET
# =========================================================

class PasswordResetView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        send_password_reset_for_email(email)

        return Response(
            {
                "detail": (
                    "If an account exists, password reset "
                    "instructions have been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, uidb64, token):
        user = get_active_user(uidb64)

        if (
            user is None
            or not default_token_generator.check_token(user, token)
        ):
            return Response(
                INVALID_PASSWORD_RESET_RESPONSE,
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = PasswordResetConfirmSerializer(
            data=request.data,
            context={"user": user},
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            PASSWORD_RESET_SUCCESS_RESPONSE,
            status=status.HTTP_200_OK,
        )


# =========================================================
# REGISTRATION
# =========================================================

class RegistrationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        token = generate_activation_token(user)

        activation_url = build_activation_url(
            user,
            token,
        )

        send_activation_email(
            user,
            activation_url,
        )

        response_data = {
            "user": {
                "id": user.id,
                "email": user.email,
            },
            "token": token,
        }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# LOGIN
# =========================================================

class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        refresh = RefreshToken.for_user(
            serializer.validated_data["user"]
        )

        response = Response(
            {"message": "Login successful."},
            status=status.HTTP_200_OK,
        )

        set_auth_cookies(
            response,
            refresh,
        )

        return response


# =========================================================
# LOGOUT
# =========================================================

class LogoutView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LogoutSerializer(
            data=request.COOKIES
        )

        serializer.is_valid(raise_exception=True)

        refresh = serializer.validated_data["refresh"]
        refresh.blacklist()

        response = Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK,
        )

        clear_auth_cookies(response)

        return response


# =========================================================
# TOKEN REFRESH
# =========================================================

class TokenRefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(
            data=request.COOKIES
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = serializer.validated_data["refresh"]

        response = Response(
            {"message": "Token refreshed."},
            status=status.HTTP_200_OK,
        )

        set_access_token_cookie(
            response,
            refresh,
        )

        return response


# =========================================================
# ACCOUNT ACTIVATION
# =========================================================

class AccountActivationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        user = activate_user(
            uidb64,
            token,
        )

        if user is None:
            return Response(
                {"message": "Activation failed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Account successfully activated."},
            status=status.HTTP_200_OK,
        )
