from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Avg
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class Profile(models.Model):
    ROLE_STUDENT = 'student'
    ROLE_EMPLOYER = 'employer'
    ROLE_CHOICES = [
        (ROLE_STUDENT, 'Student'),
        (ROLE_EMPLOYER, 'Employer'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)
    display_name = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    avatar_url = models.URLField(max_length=500, blank=True)
    avatar_file = models.FileField(upload_to='avatars/', blank=True, null=True)
    is_verified = models.BooleanField(default=True)
    skills = models.CharField(
        max_length=500,
        blank=True,
        help_text='Comma-separated skills (e.g., Python, React, Figma)',
    )

    # Student-specific fields
    education_school = models.CharField(max_length=160, blank=True)
    education_degree = models.CharField(max_length=160, blank=True)
    graduation_year = models.CharField(max_length=20, blank=True)
    coursework = models.CharField(max_length=300, blank=True)
    availability_weekdays = models.CharField(max_length=100, blank=True, default='Evenings Only')
    availability_weekends = models.CharField(max_length=100, blank=True, default='Open Availability')
    max_hours_per_week = models.PositiveIntegerField(default=20)
    hourly_rate = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('400.00'))

    # Employer-specific fields
    company_name = models.CharField(max_length=160, blank=True)
    company_industry = models.CharField(max_length=120, blank=True)
    company_website = models.URLField(max_length=300, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} ({self.get_role_display()})"

    @property
    def full_name(self):
        if self.role == self.ROLE_EMPLOYER and self.company_name:
            return self.company_name
        if self.display_name:
            return self.display_name
        full = self.user.get_full_name()
        return full or self.user.username

    @property
    def initials(self):
        parts = self.full_name.strip().split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        return (self.full_name[:2] or 'WB').upper()

    @property
    def avatar_src(self):
        if self.avatar_file:
            return self.avatar_file.url
        return self.avatar_url or ''

    @property
    def skill_list(self):
        return [s.strip() for s in self.skills.split(',') if s.strip()]

    @property
    def avg_rating(self):
        agg = self.user.received_reviews.aggregate(avg=Avg('rating'))['avg']
        return round(float(agg), 1) if agg is not None else 0.0

    @property
    def review_count(self):
        return self.user.received_reviews.count()

    @property
    def completed_gigs_count(self):
        if self.role == self.ROLE_EMPLOYER:
            return Application.objects.filter(
                job__employer=self.user,
                status=Application.STATUS_COMPLETED,
            ).count()
        return self.user.applications.filter(status=Application.STATUS_COMPLETED).count()


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(
            user=instance,
            defaults={
                'display_name': instance.get_full_name() or instance.username,
            },
        )


class Job(models.Model):
    CATEGORY_WEB = 'web_dev'
    CATEGORY_CONTENT = 'content'
    CATEGORY_DATA = 'data_admin'
    CATEGORY_DESIGN = 'design'
    CATEGORY_WRITING = 'writing'
    CATEGORY_TUTORING = 'tutoring'
    CATEGORY_CHOICES = [
        (CATEGORY_WEB, 'Web Development'),
        (CATEGORY_CONTENT, 'Content Creation'),
        (CATEGORY_DATA, 'Data Entry & Admin'),
        (CATEGORY_DESIGN, 'Graphic Design'),
        (CATEGORY_WRITING, 'Writing & Translation'),
        (CATEGORY_TUTORING, 'Tutoring & Research'),
    ]

    WORK_REMOTE = 'remote'
    WORK_HYBRID = 'hybrid'
    WORK_ONSITE = 'onsite'
    WORK_MODE_CHOICES = [
        (WORK_REMOTE, 'Remote'),
        (WORK_HYBRID, 'Hybrid'),
        (WORK_ONSITE, 'On-site'),
    ]

    PAY_HOURLY = 'hourly'
    PAY_FIXED = 'fixed'
    PAYMENT_TYPE_CHOICES = [
        (PAY_HOURLY, 'Hourly Rate'),
        (PAY_FIXED, 'Fixed Project'),
    ]

    STATUS_DRAFT = 'draft'
    STATUS_OPEN = 'open'
    STATUS_CLOSED = 'closed'
    STATUS_FILLED = 'filled'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_OPEN, 'Open'),
        (STATUS_CLOSED, 'Closed'),
        (STATUS_FILLED, 'Filled'),
    ]

    CATEGORY_ICONS = {
        CATEGORY_WEB: 'code',
        CATEGORY_CONTENT: 'campaign',
        CATEGORY_DATA: 'table_chart',
        CATEGORY_DESIGN: 'brush',
        CATEGORY_WRITING: 'edit_document',
        CATEGORY_TUTORING: 'school',
    }

    employer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_jobs')
    title = models.CharField(max_length=180)
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default=CATEGORY_WEB)
    description = models.TextField()
    skills_required = models.CharField(
        max_length=400,
        blank=True,
        help_text='Comma-separated skills',
    )
    location = models.CharField(max_length=120, blank=True, default='Remote / Async')
    work_mode = models.CharField(max_length=20, choices=WORK_MODE_CHOICES, default=WORK_REMOTE)
    duration = models.CharField(max_length=80, blank=True, default='Project-Based (2-4 Weeks)')
    compensation = models.DecimalField(max_digits=10, decimal_places=2)
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES, default=PAY_HOURLY)
    deadline = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    is_featured = models.BooleanField(default=False)
    requirements = models.JSONField(default=list, blank=True)
    milestones = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.employer.profile.full_name})"

    @property
    def icon_name(self):
        return self.CATEGORY_ICONS.get(self.category, 'work')

    @property
    def skill_list(self):
        return [s.strip() for s in self.skills_required.split(',') if s.strip()]

    @property
    def compensation_display(self):
        amount = f"{int(self.compensation):,}" if self.compensation == int(self.compensation) else f"{self.compensation:,.2f}"
        if self.payment_type == self.PAY_HOURLY:
            return f"₹{amount}/hr"
        return f"₹{amount} Total"

    @property
    def estimated_total_display(self):
        if self.payment_type == self.PAY_FIXED:
            return f"Fixed payout: ₹{int(self.compensation):,}"
        low = int(self.compensation * 15)
        high = int(self.compensation * 25)
        return f"Estimated total: ₹{low:,} - ₹{high:,}"

    @property
    def is_expired(self):
        if not self.deadline:
            return False
        return self.deadline < timezone.localdate()

    @property
    def applicant_count(self):
        return self.applications.count()

    @property
    def recent_applicants(self):
        return self.applications.select_related('student', 'student__profile')[:2]

    @property
    def extra_applicant_count(self):
        return max(0, self.applicant_count - 2)


class Application(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_SHORTLISTED = 'shortlisted'
    STATUS_ACCEPTED = 'accepted'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_SHORTLISTED, 'Shortlisted'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    cover_note = models.TextField(blank=True)
    portfolio_url = models.URLField(max_length=400, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('job', 'student')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.username} -> {self.job.title} ({self.status})"


class SavedJob(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_jobs')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'job')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} saved {self.job.title}"


class Earning(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='earnings')
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='earnings')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.CharField(max_length=200)
    date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.student.username}: ₹{self.amount} ({self.date})"


class Review(models.Model):
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_reviews')
    reviewee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_reviews')
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews')
    rating = models.PositiveSmallIntegerField(default=5)
    title = models.CharField(max_length=140, blank=True)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.rating}/5 for {self.reviewee.username} by {self.reviewer.username}"


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='messages')
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username}: {self.body[:40]}"
