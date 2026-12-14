from django.contrib.auth import (
    authenticate,
    get_user_model,
    password_validation,
)
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()

GENERIC_REGISTRATION_ERROR = "Please check your input and try again."
GENERIC_LOGIN_ERROR = "Invalid email or password."
GENERIC_LOGOUT_ERROR = "Invalid or missing refresh token."
GENERIC_REFRESH_ERROR = "Invalid or missing refresh token."


class RegistrationSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirmed_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        attrs["email"] = attrs["email"].strip().lower()
        user = User(email=attrs["email"])
        if User.objects.filter(email__iexact=attrs["email"]).exists():
            raise serializers.ValidationError(GENERIC_REGISTRATION_ERROR)
        if attrs["password"] != attrs["confirmed_password"]:
            raise serializers.ValidationError(GENERIC_REGISTRATION_ERROR)
        try:
            password_validation.validate_password(attrs["password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {"password": error.messages}
            ) from error
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirmed_password")
        validated_data["is_active"] = False
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        user = authenticate(
            request=self.context.get("request"),
            email=email,
            password=attrs["password"],
        )
        if user is None:
            raise serializers.ValidationError(GENERIC_LOGIN_ERROR)
        attrs["user"] = user
        return attrs


class LogoutSerializer(serializers.Serializer):

    refresh_token = serializers.CharField(
        write_only=True,
        required=False,
    )

    def validate(self, attrs):
        token = attrs.get("refresh_token")
        if not token:
            raise serializers.ValidationError(GENERIC_LOGOUT_ERROR)
        try:
            attrs["refresh"] = RefreshToken(token)
        except TokenError as error:
            raise serializers.ValidationError(GENERIC_LOGOUT_ERROR) from error
        return attrs


class TokenRefreshSerializer(serializers.Serializer):

    refresh_token = serializers.CharField(
        write_only=True,
        required=False,
    )

    def validate(self, attrs):
        token = attrs.get("refresh_token")
        if not token:
            raise serializers.ValidationError(GENERIC_REFRESH_ERROR)
        try:
            attrs["refresh"] = RefreshToken(token)
        except TokenError as error:
            raise serializers.ValidationError(
                GENERIC_REFRESH_ERROR
            ) from error
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()

class PasswordResetConfirmSerializer(serializers.Serializer):

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                "Passwords do not match."
            )
        user = self.context["user"]
        try:
            password_validation.validate_password(
                attrs["new_password"], user
            )
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {"new_password": error.messages}
            ) from error
        return attrs

    def create(self, validated_data):
        user = self.context["user"]
        user.set_password(validated_data["new_password"])
        user.save(update_fields=["password"])
        return user
