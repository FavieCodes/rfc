import uuid
import jwt
import datetime
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status


class DevTokenView(APIView):
    """
    Development-only endpoint to generate test tokens.
    Returns a JWT that the interactive UI can use for testing.
    Only available when DEBUG=True.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if not settings.DEBUG:
            return Response(
                {'status': 'error', 'message': 'Not available in production.'},
                status=status.HTTP_404_NOT_FOUND
            )

        role = request.data.get('role', 'trainer')
        if role not in ('trainer', 'client'):
            return Response(
                {'status': 'error', 'message': 'role must be trainer or client'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_id = str(uuid.uuid4())
        payload = {
            'sub': user_id,
            'role': role,
            'email': f'{role}_{user_id[:8]}@dev.local',
            'name': f'Dev {role.title()}',
            'iat': datetime.datetime.utcnow(),
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        }

        token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm='HS256')

        return Response({
            'status': 'success',
            'message': f'Dev token for {role} generated (24h expiry).',
            'code': 'DEV_TOKEN_ISSUED',
            'data': {
                'token': token,
                'user_id': user_id,
                'role': role,
                'email': payload['email'],
                'note': 'This token is only valid in DEBUG mode.',
            }
        }, status=status.HTTP_201_CREATED)
