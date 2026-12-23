from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import KBEntry


class RegisterSerializer(serializers.Serializer):
    # Only these fields are read, so a client can never set `role` or `api_key`.
    username = serializers.CharField(
        max_length=150,
        validators=[
            UnicodeUsernameValidator(),
            UniqueValidator(queryset=User.objects.all(), message="Username already exists."),
        ],
    )
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
    company_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(max_length=254)

    def validate(self, attrs):
        candidate = User(username=attrs["username"], email=attrs["email"])
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)


class SearchSerializer(serializers.Serializer):
    search = serializers.CharField(max_length=255)  # required, trimmed, non-blank


class KBEntrySerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)  # the brief's example returns a string

    class Meta:
        model = KBEntry
        fields = ["id", "question", "answer", "category"]
