from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wrap DRF error responses with a consistent structure."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and 'detail' in detail:
        message = str(detail['detail'])
    elif isinstance(detail, list) and detail:
        message = str(detail[0])
    else:
        message = 'Validation error. Please check your input.'

    response.data = {
        'success': False,
        'error': message,
        'details': detail,
    }
    return response
