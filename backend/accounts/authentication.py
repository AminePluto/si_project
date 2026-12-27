from django.core.exceptions import ValidationError

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.settings import api_settings

from .models import User


class AccountJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        try:
            user_id = validated_token[api_settings.USER_ID_CLAIM]
            user = User.objects.get(
                **{api_settings.USER_ID_FIELD: user_id}
            )
        except (
            KeyError,
            User.DoesNotExist,
            ValidationError,
            ValueError,
            TypeError,
        ):
            raise AuthenticationFailed(
                "User not found.",
                code="user_not_found",
            )

        if not user.is_active:
            raise AuthenticationFailed(
                "User is inactive.",
                code="user_inactive",
            )

        return user
