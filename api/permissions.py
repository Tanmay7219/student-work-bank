from rest_framework.permissions import SAFE_METHODS, BasePermission

from workbank.models import Profile


class IsEmployer(BasePermission):
    message = 'Only employer accounts can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.profile.role == Profile.ROLE_EMPLOYER
        )


class IsStudent(BasePermission):
    message = 'Only student accounts can perform this action.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.profile.role == Profile.ROLE_STUDENT
        )


class IsJobOwnerOrReadOnly(BasePermission):
    message = 'You can only modify your own job listings.'

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_authenticated and obj.employer_id == request.user.id


class IsProfileOwnerOrReadOnly(BasePermission):
    message = 'You can only edit your own profile.'

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_authenticated and obj.user_id == request.user.id


class IsApplicationParticipant(BasePermission):
    message = 'You do not have permission to access this application.'

    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False
        if request.method == 'DELETE':
            return obj.student_id == request.user.id
        if request.method in ('PATCH', 'PUT'):
            return obj.job.employer_id == request.user.id
        return obj.student_id == request.user.id or obj.job.employer_id == request.user.id


class IsReviewAuthorOrReadOnly(BasePermission):
    message = 'You can only delete reviews you authored.'

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_authenticated and obj.reviewer_id == request.user.id
