from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler to match the Go service's
    response envelope: { status, message, code, errors }
    """
    response = exception_handler(exc, context)

    if response is not None:
        code = 'API_ERROR'
        message = 'An error occurred.'

        if response.status_code == 401:
            code = 'AUTH_UNAUTHORIZED'
            message = 'Authentication required.'
        elif response.status_code == 403:
            code = 'AUTH_FORBIDDEN'
            message = str(exc.detail) if hasattr(exc, 'detail') else 'Forbidden.'
        elif response.status_code == 404:
            code = 'NOT_FOUND'
            message = 'Resource not found.'
        elif response.status_code == 405:
            code = 'METHOD_NOT_ALLOWED'
            message = 'Method not allowed.'
        elif response.status_code == 400:
            code = 'VALIDATION_ERROR'
            message = 'Validation failed.'
        elif response.status_code == 409:
            code = 'CONFLICT'
            message = str(exc.detail) if hasattr(exc, 'detail') else 'Conflict.'

        errors = response.data if isinstance(response.data, (list, dict)) else []

        response.data = {
            'status': 'error',
            'message': message,
            'code': code,
            'errors': errors,
        }

    return response
