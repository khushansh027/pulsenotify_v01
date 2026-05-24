from django.contrib.auth.models import User
from rest_framework import serializers

from .models import PriceAlert


class RegisterSerializer(serializers.Serializer):
    """
        Validates registration input and creates a User.

        We use a plain Serializer (not ModelSerializer) here because:
        - We need to call create_user() to hash the password properly
        - ModelSerializer's create() would store the password as plain text
    """
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)  # Never include in responses
    email = serializers.EmailField()

    # Field-level validation runs automatically when serializer.is_valid() is called in views.py.
    # DRF auto detects which method to use in case of mutiple methods.
    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            email=validated_data['email'],
        )


class LoginSerializer(serializers.Serializer):
    # Validates the login request fields before we call Django's authenticate()
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class PriceAlertSerializer(serializers.ModelSerializer):
    #Serializes PriceAlert for both creation (POST) and listing (GET).

    class Meta:
        model = PriceAlert
        fields = ['id', 'origin', 'destination', 'threshold_price', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']
