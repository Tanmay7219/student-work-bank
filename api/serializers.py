from decimal import Decimal

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from workbank.models import Application, Earning, Job, Message, Profile, Review, SavedJob


class ProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    full_name = serializers.CharField(read_only=True)
    initials = serializers.CharField(read_only=True)
    avatar_src = serializers.CharField(read_only=True)
    skill_list = serializers.ListField(child=serializers.CharField(), read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    completed_gigs_count = serializers.IntegerField(read_only=True)
    date_joined = serializers.DateTimeField(source='user.date_joined', read_only=True)

    class Meta:
        model = Profile
        fields = [
            'user_id',
            'email',
            'role',
            'display_name',
            'full_name',
            'initials',
            'headline',
            'bio',
            'location',
            'avatar_url',
            'avatar_src',
            'is_verified',
            'skills',
            'skill_list',
            'education_school',
            'education_degree',
            'graduation_year',
            'coursework',
            'availability_weekdays',
            'availability_weekends',
            'max_hours_per_week',
            'hourly_rate',
            'company_name',
            'company_industry',
            'company_website',
            'avg_rating',
            'review_count',
            'completed_gigs_count',
            'date_joined',
        ]
        read_only_fields = ['role', 'is_verified']


class RegisterSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=Profile.ROLE_CHOICES, default=Profile.ROLE_STUDENT)
    full_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return email

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        email = validated_data['email']
        password = validated_data['password']
        role = validated_data['role']
        raw_name = (validated_data.get('full_name') or '').strip()
        default_name = raw_name or email.split('@')[0].replace('.', ' ').replace('_', ' ').title()

        user = User.objects.create_user(username=email, email=email, password=password)
        profile = user.profile
        profile.role = role
        profile.display_name = default_name
        if role == Profile.ROLE_EMPLOYER:
            profile.company_name = default_name
            profile.headline = 'Verified Employer'
        else:
            profile.headline = 'University Student'
        profile.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs['email'].strip().lower()
        password = attrs['password']
        user = authenticate(username=email, password=password)
        if user is None:
            matched = User.objects.filter(email__iexact=email).first()
            if matched:
                user = authenticate(username=matched.username, password=password)
        if user is None:
            raise serializers.ValidationError('Invalid email address or password.')
        if not user.is_active:
            raise serializers.ValidationError('This account is disabled.')
        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context['request'].user)
        return value


class EmployerSummarySerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='id', read_only=True)
    full_name = serializers.CharField(source='profile.full_name', read_only=True)
    initials = serializers.CharField(source='profile.initials', read_only=True)
    avatar_src = serializers.CharField(source='profile.avatar_src', read_only=True)
    headline = serializers.CharField(source='profile.headline', read_only=True)
    company_industry = serializers.CharField(source='profile.company_industry', read_only=True)
    location = serializers.CharField(source='profile.location', read_only=True)
    is_verified = serializers.BooleanField(source='profile.is_verified', read_only=True)
    avg_rating = serializers.FloatField(source='profile.avg_rating', read_only=True)
    review_count = serializers.IntegerField(source='profile.review_count', read_only=True)

    class Meta:
        model = User
        fields = [
            'user_id',
            'full_name',
            'initials',
            'avatar_src',
            'headline',
            'company_industry',
            'location',
            'is_verified',
            'avg_rating',
            'review_count',
        ]


class JobSerializer(serializers.ModelSerializer):
    employer = EmployerSummarySerializer(read_only=True)
    icon_name = serializers.CharField(read_only=True)
    skill_list = serializers.ListField(child=serializers.CharField(), read_only=True)
    compensation_display = serializers.CharField(read_only=True)
    estimated_total_display = serializers.CharField(read_only=True)
    applicant_count = serializers.IntegerField(read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    work_mode_display = serializers.CharField(source='get_work_mode_display', read_only=True)
    payment_type_display = serializers.CharField(source='get_payment_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_saved = serializers.SerializerMethodField()
    has_applied = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            'id',
            'employer',
            'title',
            'category',
            'category_display',
            'description',
            'skills_required',
            'skill_list',
            'location',
            'work_mode',
            'work_mode_display',
            'duration',
            'compensation',
            'compensation_display',
            'estimated_total_display',
            'payment_type',
            'payment_type_display',
            'deadline',
            'status',
            'status_display',
            'is_featured',
            'icon_name',
            'requirements',
            'milestones',
            'applicant_count',
            'is_saved',
            'has_applied',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'employer', 'is_featured', 'created_at', 'updated_at']

    def validate_compensation(self, value):
        if value <= Decimal('0'):
            raise serializers.ValidationError('Compensation must be greater than zero.')
        return value

    def get_is_saved(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        saved_ids = self.context.get('saved_job_ids')
        if saved_ids is not None:
            return obj.id in saved_ids
        return SavedJob.objects.filter(user=request.user, job=obj).exists()

    def get_has_applied(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        applied_ids = self.context.get('applied_job_ids')
        if applied_ids is not None:
            return obj.id in applied_ids
        return Application.objects.filter(student=request.user, job=obj).exists()


class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_compensation_display = serializers.CharField(source='job.compensation_display', read_only=True)
    employer_name = serializers.CharField(source='job.employer.profile.full_name', read_only=True)
    student_info = EmployerSummarySerializer(source='student', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Application
        fields = [
            'id',
            'job',
            'job_title',
            'job_compensation_display',
            'employer_name',
            'student_info',
            'cover_note',
            'portfolio_url',
            'status',
            'status_display',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'student_info', 'created_at', 'updated_at']

    def validate_job(self, value):
        if self.instance is None and value.status != Job.STATUS_OPEN:
            raise serializers.ValidationError('This job listing is not open for applications.')
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if self.instance is None and request:
            job = attrs.get('job')
            if Application.objects.filter(job=job, student=request.user).exists():
                raise serializers.ValidationError('You have already applied to this listing.')
        return attrs


class SavedJobSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)

    class Meta:
        model = SavedJob
        fields = ['id', 'job', 'created_at']


class EarningSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True, default=None)

    class Meta:
        model = Earning
        fields = ['id', 'job', 'job_title', 'amount', 'description', 'date', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_info = EmployerSummarySerializer(source='reviewer', read_only=True)
    reviewee_name = serializers.CharField(source='reviewee.profile.full_name', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id',
            'reviewer_info',
            'reviewee',
            'reviewee_name',
            'job',
            'rating',
            'title',
            'comment',
            'created_at',
        ]
        read_only_fields = ['id', 'reviewer_info', 'created_at']

    def validate_rating(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value

    def validate_reviewee(self, value):
        request = self.context.get('request')
        if request and value.id == request.user.id:
            raise serializers.ValidationError('You cannot review yourself.')
        return value


class MessageSerializer(serializers.ModelSerializer):
    sender_info = EmployerSummarySerializer(source='sender', read_only=True)
    recipient_info = EmployerSummarySerializer(source='recipient', read_only=True)

    class Meta:
        model = Message
        fields = [
            'id',
            'sender_info',
            'recipient',
            'recipient_info',
            'job',
            'body',
            'is_read',
            'created_at',
        ]
        read_only_fields = ['id', 'sender_info', 'recipient_info', 'is_read', 'created_at']

    def validate_recipient(self, value):
        request = self.context.get('request')
        if request and value.id == request.user.id:
            raise serializers.ValidationError('You cannot send a message to yourself.')
        return value
