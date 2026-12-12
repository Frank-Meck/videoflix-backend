from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.utils import (
    activate_user,
    build_activation_url,
    clear_auth_cookies,
    generate_activation_token,
    send_activation_email,
    set_auth_cookies,
)
from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    RegistrationSerializer,
)


class RegistrationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token = generate_activation_token(user)
        activation_url = build_activation_url(user, token)
        send_activation_email(user, activation_url)
        response_data = {
            "user": {"id": user.id, "email": user.email},
            "token": token,
        }
        return Response(response_data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        refresh = RefreshToken.for_user(serializer.validated_data["user"])
        response = Response(
            {"message": "Login successful."},
            status=status.HTTP_200_OK,
        )
        set_auth_cookies(response, refresh)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LogoutSerializer(
            data={"refresh_token": request.COOKIES.get("refresh_token")}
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


class AccountActivationView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        user = activate_user(uidb64, token)

        if user is None:
            return Response(
                {"message": "Activation failed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Account successfully activated."},
            status=status.HTTP_200_OK,
        )