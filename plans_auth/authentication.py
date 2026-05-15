import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import RemoteUser


class GoJWTAuthentication(BaseAuthentication):
    """
    Validates JWT tokens issued by the Go auth service.
    Stateless — no DB hit. Shares the same JWT_SECRET_KEY as Go.
    """

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ', 1)[1].strip()

        # Skip dev tokens (handled by DevTokenAuthentication)
        if token.startswith('dev-'):
            return None

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=['HS256'],
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token has expired.')
        except jwt.InvalidTokenError as e:
            raise AuthenticationFailed(f'Invalid token: {e}')

        user = RemoteUser(payload)
        return (user, token)


class DevTokenAuthentication(BaseAuthentication):
    """
    Development-only authentication.
    Accepts tokens like: dev-trainer-<uuid> or dev-client-<uuid>
    NEVER use in production.
    """

    def authenticate(self, request):
        if not settings.DEBUG:
            return None

        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer dev-'):
            return None

        token = auth_header.split(' ', 1)[1].strip()
        # Format: dev-<role>-<uuid>
        parts = token.split('-', 2)
        if len(parts) < 3 or parts[0] != 'dev':
            return None

        role = parts[1]  # 'trainer' or 'client'
        user_id = parts[2]

        if role not in ('trainer', 'client'):
            return None

        user = RemoteUser({
            'sub': user_id,
            'role': role,
            'email': f'{role}@dev.local',
            'name': f'Dev {role.title()}',
        })
        return (user, token)
