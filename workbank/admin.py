from django.contrib import admin

from .models import Application, Earning, Job, Message, Profile, Review, SavedJob


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'full_name', 'is_verified', 'hourly_rate')
    list_filter = ('role', 'is_verified')
    search_fields = ('user__username', 'user__email', 'display_name', 'company_name', 'skills')


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'employer', 'category', 'compensation', 'payment_type', 'status', 'is_featured', 'deadline')
    list_filter = ('status', 'category', 'payment_type', 'work_mode', 'is_featured')
    search_fields = ('title', 'description', 'skills_required', 'location')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'student', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('job__title', 'student__username')


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'created_at')


@admin.register(Earning)
class EarningAdmin(admin.ModelAdmin):
    list_display = ('student', 'amount', 'description', 'date')
    list_filter = ('date',)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('reviewee', 'reviewer', 'rating', 'title', 'created_at')
    list_filter = ('rating',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'is_read', 'created_at')
    list_filter = ('is_read',)
