from .models import Message


def nav_context(request):
    unread_count = 0
    if request.user.is_authenticated:
        unread_count = Message.objects.filter(recipient=request.user, is_read=False).count()
    return {
        'unread_messages_count': unread_count,
    }
