from django.contrib.auth import (
    authenticate,
    get_user_model,
    password_validation,
)
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers


User = get_user_model()

GENERIC_REGISTRATION_ERROR = "Please check your input and try again."
GENERIC_LOGIN_ERROR = "Invalid email or password."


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