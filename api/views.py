from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from workbank.models import Application, Earning, Job, Message, Profile, Review, SavedJob

from .permissions import (
    IsApplicationParticipant,
    IsEmployer,
    IsJobOwnerOrReadOnly,
    IsProfileOwnerOrReadOnly,
    IsReviewAuthorOrReadOnly,
    IsStudent,
)
from .serializers import (
    ApplicationSerializer,
    ChangePasswordSerializer,
    EarningSerializer,
    EmployerSummarySerializer,
    JobSerializer,
    LoginSerializer,
    MessageSerializer,
    ProfileSerializer,
    RegisterSerializer,
    ReviewSerializer,
    SavedJobSerializer,
)


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def _format_inr(amount):
    return f"₹{int(round(float(amount or 0))):,}"


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'success': True,
                'message': f'Account created for {user.profile.full_name}.',
                'user': ProfileSerializer(user.profile).data,
                'tokens': _issue_tokens(user),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        return Response(
            {
                'success': True,
                'message': f'Welcome back, {user.profile.full_name}!',
                'user': ProfileSerializer(user.profile).data,
                'tokens': _issue_tokens(user),
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                return Response(
                    {'success': False, 'error': 'Invalid or expired refresh token.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response({'success': True, 'message': 'Logged out successfully.'})


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfileSerializer(request.user.profile).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user.profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'success': True, 'message': 'Password updated successfully.'})


class StatsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        student_count = Profile.objects.filter(role=Profile.ROLE_STUDENT).count()
        completed_count = Application.objects.filter(status=Application.STATUS_COMPLETED).count()
        total_earnings = Earning.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        avg_rating = Review.objects.aggregate(avg=Avg('rating'))['avg']
        open_jobs_count = Job.objects.filter(status=Job.STATUS_OPEN).count()
        featured = (
            Job.objects.filter(status=Job.STATUS_OPEN)
            .select_related('employer', 'employer__profile')
            .order_by('-is_featured', '-created_at')
            .first()
        )
        return Response(
            {
                'students_placed': completed_count + student_count,
                'total_earnings': float(total_earnings),
                'total_earnings_display': _format_inr(total_earnings),
                'avg_rating': round(float(avg_rating), 1) if avg_rating else 5.0,
                'open_jobs_count': open_jobs_count,
                'featured_job': JobSerializer(featured, context={'request': request}).data if featured else None,
            }
        )


class JobViewSet(viewsets.ModelViewSet):
    serializer_class = JobSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsEmployer()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsJobOwnerOrReadOnly()]
        if self.action == 'toggle_save':
            return [IsAuthenticated()]
        return [IsAuthenticatedOrReadOnly()]

    def get_queryset(self):
        qs = (
            Job.objects.select_related('employer', 'employer__profile')
            .annotate(app_count=Count('applications'))
        )
        params = self.request.query_params
        mine = params.get('mine') == '1'

        if mine and self.request.user.is_authenticated:
            qs = qs.filter(employer=self.request.user)
        elif self.action == 'list':
            status_param = params.get('status', Job.STATUS_OPEN)
            if status_param == 'all' and self.request.user.is_authenticated:
                qs = qs.filter(Q(status=Job.STATUS_OPEN) | Q(employer=self.request.user))
            else:
                qs = qs.filter(status=status_param)
        else:
            if self.request.user.is_authenticated:
                qs = qs.filter(~Q(status=Job.STATUS_DRAFT) | Q(employer=self.request.user))
            else:
                qs = qs.exclude(status=Job.STATUS_DRAFT)

        q = (params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(skills_required__icontains=q)
                | Q(location__icontains=q)
                | Q(employer__profile__company_name__icontains=q)
            )

        categories = [c for c in params.getlist('category') if c]
        if categories:
            qs = qs.filter(category__in=categories)

        min_pay = params.get('min_pay')
        if min_pay:
            try:
                qs = qs.filter(compensation__gte=Decimal(min_pay))
            except Exception:
                pass

        max_pay = params.get('max_pay')
        if max_pay:
            try:
                qs = qs.filter(compensation__lte=Decimal(max_pay))
            except Exception:
                pass

        deadline_filter = params.get('deadline')
        today = timezone.localdate()
        if deadline_filter == '7':
            qs = qs.filter(deadline__isnull=False, deadline__gte=today, deadline__lte=today + timedelta(days=7))
        elif deadline_filter == '30':
            qs = qs.filter(deadline__isnull=False, deadline__gte=today, deadline__lte=today + timedelta(days=30))

        if params.get('saved') == '1' and self.request.user.is_authenticated:
            saved_ids = SavedJob.objects.filter(user=self.request.user).values_list('job_id', flat=True)
            qs = qs.filter(id__in=saved_ids)

        sort = params.get('sort', 'relevant')
        if sort == 'highest':
            qs = qs.order_by('-compensation', '-created_at')
        elif sort == 'newest':
            qs = qs.order_by('-created_at')
        else:
            qs = qs.order_by('-is_featured', '-created_at')

        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        if self.request.user.is_authenticated:
            ctx['saved_job_ids'] = set(
                SavedJob.objects.filter(user=self.request.user).values_list('job_id', flat=True)
            )
            ctx['applied_job_ids'] = set(
                Application.objects.filter(student=self.request.user).values_list('job_id', flat=True)
            )
        return ctx

    def perform_create(self, serializer):
        serializer.save(employer=self.request.user)

    @action(detail=True, methods=['post'], url_path='save')
    def toggle_save(self, request, pk=None):
        job = self.get_object()
        existing = SavedJob.objects.filter(user=request.user, job=job).first()
        if existing:
            existing.delete()
            return Response({'saved': False, 'message': 'Removed from saved opportunities.'})
        SavedJob.objects.create(user=request.user, job=job)
        return Response({'saved': True, 'message': 'Saved to your bookmarks.'}, status=status.HTTP_201_CREATED)


class SavedJobListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SavedJobSerializer

    def get_queryset(self):
        return SavedJob.objects.filter(user=self.request.user).select_related(
            'job', 'job__employer', 'job__employer__profile'
        )


class ApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsStudent()]
        return [IsAuthenticated(), IsApplicationParticipant()]

    def get_queryset(self):
        user = self.request.user
        qs = Application.objects.select_related(
            'job', 'job__employer', 'job__employer__profile', 'student', 'student__profile'
        )
        if user.profile.role == Profile.ROLE_EMPLOYER:
            return qs.filter(job__employer=user)
        return qs.filter(student=user)

    def perform_create(self, serializer):
        serializer.save(student=self.request.user, status=Application.STATUS_PENDING)

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        app = serializer.save()
        if app.status == Application.STATUS_COMPLETED and old_status != Application.STATUS_COMPLETED:
            payout = app.job.compensation if app.job.payment_type == Job.PAY_FIXED else app.job.compensation * 15
            Earning.objects.create(
                student=app.student,
                job=app.job,
                amount=payout,
                description=f'Completed: {app.job.title}',
                date=timezone.localdate(),
            )


class EarningListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        period = request.query_params.get('period', '30d')
        today = timezone.localdate()
        earnings = Earning.objects.filter(student=request.user).select_related('job')

        if period == 'ytd':
            start_date = today.replace(month=1, day=1)
            buckets = []
            for m in range(1, today.month + 1):
                total = (
                    earnings.filter(date__year=today.year, date__month=m).aggregate(s=Sum('amount'))['s']
                    or Decimal('0')
                )
                buckets.append({
                    'label': timezone.datetime(today.year, m, 1).strftime('%b'),
                    'amount': float(total),
                    'display': _format_inr(total),
                })
            buckets = buckets[-6:]
        else:
            period = '30d'
            start_date = today - timedelta(days=34)
            buckets = []
            for idx in range(5):
                w_end = today - timedelta(days=(4 - idx) * 7)
                w_start = w_end - timedelta(days=6)
                total = earnings.filter(date__range=(w_start, w_end)).aggregate(s=Sum('amount'))['s'] or Decimal('0')
                buckets.append({
                    'label': w_end.strftime('%d %b'),
                    'amount': float(total),
                    'display': _format_inr(total),
                })

        period_total = earnings.filter(date__gte=start_date).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        all_time_total = earnings.aggregate(s=Sum('amount'))['s'] or Decimal('0')

        return Response(
            {
                'period': period,
                'period_total': float(period_total),
                'period_total_display': _format_inr(period_total),
                'all_time_total': float(all_time_total),
                'all_time_total_display': _format_inr(all_time_total),
                'buckets': buckets,
                'results': EarningSerializer(earnings, many=True).data,
            }
        )


class ProfileViewSet(viewsets.ModelViewSet):
    serializer_class = ProfileSerializer
    lookup_field = 'user_id'
    http_method_names = ['get', 'patch', 'put', 'head', 'options']

    def get_permissions(self):
        return [IsAuthenticatedOrReadOnly(), IsProfileOwnerOrReadOnly()]

    def get_queryset(self):
        qs = Profile.objects.select_related('user').order_by('-created_at')
        role = self.request.query_params.get('role')
        if role in (Profile.ROLE_STUDENT, Profile.ROLE_EMPLOYER):
            qs = qs.filter(role=role)
        q = (self.request.query_params.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(display_name__icontains=q)
                | Q(company_name__icontains=q)
                | Q(skills__icontains=q)
                | Q(headline__icontains=q)
            )
        return qs


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated()]
        return [IsAuthenticatedOrReadOnly(), IsReviewAuthorOrReadOnly()]

    def get_queryset(self):
        qs = Review.objects.select_related(
            'reviewer', 'reviewer__profile', 'reviewee', 'reviewee__profile', 'job'
        )
        reviewee_id = self.request.query_params.get('reviewee')
        if reviewee_id and reviewee_id.isdigit():
            qs = qs.filter(reviewee_id=int(reviewee_id))
        return qs

    def perform_create(self, serializer):
        serializer.save(reviewer=self.request.user)


class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    http_method_names = ['get', 'post', 'head', 'options']
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Message.objects.filter(Q(sender=user) | Q(recipient=user)).select_related(
            'sender', 'sender__profile', 'recipient', 'recipient__profile', 'job'
        )
        partner_id = self.request.query_params.get('with')
        if partner_id and partner_id.isdigit():
            qs = qs.filter(Q(sender_id=int(partner_id)) | Q(recipient_id=int(partner_id)))
        return qs

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

    @action(detail=False, methods=['get'], url_path='threads')
    def threads(self, request):
        user = request.user
        msgs = Message.objects.filter(Q(sender=user) | Q(recipient=user)).order_by('-created_at')
        seen = set()
        result = []
        for m in msgs:
            other_id = m.recipient_id if m.sender_id == user.id else m.sender_id
            if other_id in seen:
                continue
            seen.add(other_id)
            partner = User.objects.select_related('profile').get(pk=other_id)
            unread = Message.objects.filter(sender=partner, recipient=user, is_read=False).count()
            result.append({
                'partner': EmployerSummarySerializer(partner).data,
                'last_message': MessageSerializer(m).data,
                'unread_count': unread,
            })
        return Response(result)

    @action(detail=False, methods=['post'], url_path=r'mark-read/(?P<user_id>\d+)')
    def mark_read(self, request, user_id=None):
        partner = get_object_or_404(User, pk=user_id)
        updated = Message.objects.filter(sender=partner, recipient=request.user, is_read=False).update(is_read=True)
        return Response({'success': True, 'marked_read': updated})
