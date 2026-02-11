from dataclasses import dataclass

from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, TokenAuthentication, get_authorization_header


class BearerTokenAuthentication(TokenAuthentication):
    keyword = "Bearer"


@dataclass
class ServicePrincipal:
    token_id: str

    @property
    def is_authenticated(self) -> bool:
        return True


class EnvBearerAuthentication(BaseAuthentication):
    keyword = b"bearer"

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        if not auth:
            raise exceptions.AuthenticationFailed("Authentication credentials were not provided.")

        if auth[0].lower() != self.keyword:
            return None

        if len(auth) == 1:
            raise exceptions.AuthenticationFailed("Invalid Bearer token header. No credentials provided.")

        if len(auth) > 2:
            raise exceptions.AuthenticationFailed("Invalid Bearer token header.")

        try:
            token = auth[1].decode("utf-8")
        except UnicodeError as exc:
            raise exceptions.AuthenticationFailed("Invalid Bearer token header.") from exc

        valid_tokens = set(settings.API_BEARER_TOKENS)
        if token not in valid_tokens:
            raise exceptions.AuthenticationFailed("Invalid token.")

        principal = ServicePrincipal(token_id=token[-8:] if len(token) >= 8 else token)
        return (principal, token)

    def authenticate_header(self, request):
        return "Bearer"
