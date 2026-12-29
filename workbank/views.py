from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    ApplicationForm,
    JobForm,
    LoginForm,
    MessageForm,
    ProfileEditForm,
    RegisterForm,
    ReviewForm,
)
from .models import Application, Earning, Job, Message, Profile, Review, SavedJob


def _redirect_for_role(user):
    if user.profile.role == Profile.ROLE_EMPLOYER:
        return redirect('workbank:employer_dashboard')
    return redirect('workbank:student_dashboard')


def _format_inr(amount):
    val = int(round(float(amount or 0)))
    return f"₹{val:,}"


def landing(request):
    student_count = Profile.objects.filter(role=Profile.ROLE_STUDENT).count()
    completed_count = Application.objects.filter(status=Application.STATUS_COMPLETED).count()
    total_earnings = Earning.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    avg_rating = Review.objects.aggregate(avg=Avg('rating'))['avg']
    open_jobs_count = Job.objects.filter(status=Job.STATUS_OPEN).count()
    featured_job = (
        Job.objects.filter(status=Job.STATUS_OPEN)
        .select_related('employer', 'employer__profile')
        .order_by('-is_featured', '-created_at')
        .first()
    )

    students_placed_display = f"{completed_count + student_count}" if (completed_count + student_count) > 0 else "0"
    if total_earnings >= 100000:
        earnings_display = f"₹{total_earnings / 100000:.1f}L+"
    elif total_earnings >= 1000:
        earnings_display = f"₹{total_earnings / 1000:.1f}k+"
    else:
        earnings_display = _format_inr(total_earnings)

    context = {
        'active_nav': 'home',
        'students_placed_display': students_placed_display,
        'earnings_display': earnings_display,
        'avg_rating_display': f"{avg_rating:.1f}/5" if avg_rating else "5.0/5",
        'open_jobs_count': open_jobs_count,
        'featured_job': featured_job,
    }
    return render(request, 'workbank/landing.html', context)


def register_view(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    initial_role = request.GET.get('role', Profile.ROLE_STUDENT)
    if initial_role not in (Profile.ROLE_STUDENT, Profile.ROLE_EMPLOYER):
        initial_role = Profile.ROLE_STUDENT

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            role = form.cleaned_data['role']
            raw_name = (form.cleaned_data.get('full_name') or '').strip()
            default_name = raw_name or email.split('@')[0].replace('.', ' ').replace('_', ' ').title()

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
            )
            profile = user.profile
            profile.role = role
            profile.display_name = default_name
            if role == Profile.ROLE_EMPLOYER:
                profile.company_name = default_name
                profile.headline = 'Verified Employer'
            else:
                profile.headline = 'University Student'
            profile.save()

            login(request, user)
            messages.success(request, f"Welcome to Work Bank, {profile.full_name}!")
            return _redirect_for_role(user)
    else:
        form = RegisterForm(initial={'role': initial_role})

    return render(
        request,
        'workbank/auth.html',
        {
            'mode': 'register',
            'form': form,
            'selected_role': form['role'].value() or initial_role,
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            if user is None:
                matched = User.objects.filter(email__iexact=email).first()
                if matched:
                    user = authenticate(request, username=matched.username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.profile.full_name}!")
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                return _redirect_for_role(user)
            form.add_error(None, 'Invalid email address or password.')
    else:
        form = LoginForm()

    return render(
        request,
        'workbank/auth.html',
        {
            'mode': 'login',
            'form': form,
            'selected_role': Profile.ROLE_STUDENT,
            'next_url': next_url,
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('workbank:landing')


def job_list(request):
    jobs = (
        Job.objects.filter(status=Job.STATUS_OPEN)
        .select_related('employer', 'employer__profile')
        .annotate(app_count=Count('applications'))
    )

    q = (request.GET.get('q') or '').strip()
    if q:
        jobs = jobs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(skills_required__icontains=q)
            | Q(location__icontains=q)
            | Q(employer__profile__company_name__icontains=q)
            | Q(employer__profile__display_name__icontains=q)
        )

    selected_categories = [c for c in request.GET.getlist('category') if c]
    if selected_categories:
        jobs = jobs.filter(category__in=selected_categories)

    min_pay = (request.GET.get('min_pay') or '').strip()
    if min_pay:
        try:
            jobs = jobs.filter(compensation__gte=Decimal(min_pay))
        except Exception:
            min_pay = ''

    max_pay = (request.GET.get('max_pay') or '').strip()
    if max_pay:
        try:
            jobs = jobs.filter(compensation__lte=Decimal(max_pay))
        except Exception:
            max_pay = ''

    deadline_filter = request.GET.get('deadline', 'any')
    today = timezone.localdate()
    if deadline_filter == '7':
        jobs = jobs.filter(deadline__isnull=False, deadline__gte=today, deadline__lte=today + timedelta(days=7))
    elif deadline_filter == '30':
        jobs = jobs.filter(deadline__isnull=False, deadline__gte=today, deadline__lte=today + timedelta(days=30))
    else:
        deadline_filter = 'any'

    saved_only = request.GET.get('saved') == '1'
    saved_job_ids = set()
    applied_job_ids = set()
    if request.user.is_authenticated:
        saved_job_ids = set(SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True))
        applied_job_ids = set(Application.objects.filter(student=request.user).values_list('job_id', flat=True))
        if saved_only:
            jobs = jobs.filter(id__in=saved_job_ids)

    sort = request.GET.get('sort', 'relevant')
    if sort == 'highest':
        jobs = jobs.order_by('-compensation', '-created_at')
    elif sort == 'newest':
        jobs = jobs.order_by('-created_at')
    else:
        sort = 'relevant'
        jobs = jobs.order_by('-is_featured', '-created_at')

    total_count = jobs.count()
    paginator = Paginator(jobs, 6)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'active_nav': 'jobs',
        'page_obj': page_obj,
        'total_count': total_count,
        'categories': Job.CATEGORY_CHOICES,
        'selected_categories': selected_categories,
        'q': q,
        'min_pay': min_pay,
        'max_pay': max_pay,
        'deadline_filter': deadline_filter,
        'sort': sort,
        'saved_only': saved_only,
        'saved_job_ids': saved_job_ids,
        'applied_job_ids': applied_job_ids,
        'query_string': query_params.urlencode(),
    }
    return render(request, 'workbank/job_listings.html', context)


def job_detail(request, pk):
    job = get_object_or_404(
        Job.objects.select_related('employer', 'employer__profile'),
        pk=pk,
    )
    if job.status == Job.STATUS_DRAFT and request.user != job.employer:
        messages.error(request, 'This listing is not yet published.')
        return redirect('workbank:job_list')

    is_saved = False
    user_application = None
    if request.user.is_authenticated:
        is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
        user_application = Application.objects.filter(job=job, student=request.user).first()

    requirements = job.requirements or [
        {
            'icon': 'design_services',
            'title': 'Core Skill Proficiency',
            'desc': f"Hands-on experience with {job.skills_required or job.get_category_display()}.",
        },
        {
            'icon': 'psychology',
            'title': 'Problem-Solving Mindset',
            'desc': 'Ability to explain decisions clearly and adapt feedback into polished output.',
        },
        {
            'icon': 'forum',
            'title': 'Clear Communication',
            'desc': 'Responsive with asynchronous updates and milestone check-ins.',
        },
        {
            'icon': 'inventory_2',
            'title': 'Relevant Portfolio',
            'desc': 'Share 1–2 examples, coursework, or links demonstrating your craft.',
        },
    ]

    milestones = job.milestones or [
        {
            'phase': 'Week 1',
            'title': 'Kickoff & Planning',
            'desc': 'Align on deliverables, scope, timeline, and initial concept or outline.',
            'done': True,
        },
        {
            'phase': 'Week 2–3',
            'title': 'Execution & Review',
            'desc': 'Deliver draft work, incorporate feedback, and finalize project handoff.',
            'done': False,
        },
    ]

    employer_profile = job.employer.profile
    employer_jobs_count = Job.objects.filter(employer=job.employer).exclude(status=Job.STATUS_DRAFT).count()
    apply_form = ApplicationForm()

    context = {
        'active_nav': 'jobs',
        'job': job,
        'employer_profile': employer_profile,
        'employer_jobs_count': employer_jobs_count,
        'is_saved': is_saved,
        'user_application': user_application,
        'requirements': requirements,
        'milestones': milestones,
        'apply_form': apply_form,
        'is_owner': request.user.is_authenticated and request.user == job.employer,
    }
    return render(request, 'workbank/job_detail.html', context)


@login_required
@require_POST
def apply_job(request, pk):
    job = get_object_or_404(Job, pk=pk, status=Job.STATUS_OPEN)
    if request.user.profile.role != Profile.ROLE_STUDENT:
        messages.error(request, 'Only student accounts can apply to listings.')
        return redirect('workbank:job_detail', pk=job.pk)

    if Application.objects.filter(job=job, student=request.user).exists():
        messages.info(request, 'You have already applied to this listing.')
        return redirect('workbank:job_detail', pk=job.pk)

    form = ApplicationForm(request.POST)
    if form.is_valid():
        app = form.save(commit=False)
        app.job = job
        app.student = request.user
        app.status = Application.STATUS_PENDING
        app.save()
        messages.success(request, f'Application submitted for "{job.title}"!')
    else:
        messages.error(request, 'Please check your application details (portfolio link must be a valid URL).')
    return redirect('workbank:job_detail', pk=job.pk)


@login_required
@require_POST
def toggle_save_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    saved_obj = SavedJob.objects.filter(user=request.user, job=job).first()
    if saved_obj:
        saved_obj.delete()
        saved = False
        msg = 'Removed from saved opportunities.'
    else:
        SavedJob.objects.create(user=request.user, job=job)
        saved = True
        msg = 'Saved to your bookmarks.'

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({'saved': saved, 'message': msg})

    messages.success(request, msg)
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('workbank:job_detail', pk=job.pk)


@login_required
def post_job(request):
    if request.user.profile.role != Profile.ROLE_EMPLOYER:
        messages.warning(request, 'Switch to or create an Employer account to post a new listing.')
        return redirect('workbank:student_dashboard')

    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.employer = request.user
            action = request.POST.get('action', 'publish')
            job.status = Job.STATUS_DRAFT if action == 'draft' else Job.STATUS_OPEN
            job.save()
            if job.status == Job.STATUS_DRAFT:
                messages.success(request, f'"{job.title}" saved as a draft.')
                return redirect('workbank:employer_dashboard')
            messages.success(request, f'"{job.title}" is now live!')
            return redirect('workbank:job_detail', pk=job.pk)
    else:
        form = JobForm(initial={'payment_type': Job.PAY_FIXED, 'work_mode': Job.WORK_REMOTE})

    return render(
        request,
        'workbank/post_job.html',
        {
            'active_nav': 'post',
            'form': form,
            'is_edit': False,
            'initial_skills': [],
        },
    )


@login_required
def edit_job(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            updated = form.save(commit=False)
            action = request.POST.get('action')
            if action == 'draft':
                updated.status = Job.STATUS_DRAFT
            elif action == 'publish':
                updated.status = Job.STATUS_OPEN
            updated.save()
            messages.success(request, f'Updated "{updated.title}".')
            return redirect('workbank:job_detail', pk=updated.pk)
    else:
        form = JobForm(instance=job)

    return render(
        request,
        'workbank/post_job.html',
        {
            'active_nav': 'post',
            'form': form,
            'job': job,
            'is_edit': True,
            'initial_skills': job.skill_list,
        },
    )


@login_required
@require_POST
def toggle_job_status(request, pk):
    job = get_object_or_404(Job, pk=pk, employer=request.user)
    new_status = request.POST.get('status')
    valid_statuses = dict(Job.STATUS_CHOICES).keys()
    if new_status in valid_statuses:
        job.status = new_status
        job.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Listing "{job.title}" marked as {job.get_status_display()}.')
    return redirect('workbank:employer_dashboard')


@login_required
def dashboard(request):
    return _redirect_for_role(request.user)


@login_required
def student_dashboard(request):
    if request.user.profile.role == Profile.ROLE_EMPLOYER:
        return redirect('workbank:employer_dashboard')

    profile = request.user.profile
    period = request.GET.get('period', '30d')
    today = timezone.localdate()

    if period == 'ytd':
        start_date = today.replace(month=1, day=1)
        buckets = []
        month_cursor = 1
        while month_cursor <= today.month:
            m_total = (
                Earning.objects.filter(
                    student=request.user,
                    date__year=today.year,
                    date__month=month_cursor,
                ).aggregate(s=Sum('amount'))['s']
                or Decimal('0')
            )
            label = timezone.datetime(today.year, month_cursor, 1).strftime('%b')
            buckets.append({'label': label, 'amount': float(m_total)})
            month_cursor += 1
        if len(buckets) > 6:
            buckets = buckets[-6:]
        period_label = 'Your income across recent months this year.'
    else:
        period = '30d'
        start_date = today - timedelta(days=34)
        buckets = []
        for idx in range(5):
            w_end = today - timedelta(days=(4 - idx) * 7)
            w_start = w_end - timedelta(days=6)
            w_total = (
                Earning.objects.filter(student=request.user, date__range=(w_start, w_end))
                .aggregate(s=Sum('amount'))['s']
                or Decimal('0')
            )
            buckets.append({'label': w_end.strftime('%d %b'), 'amount': float(w_total)})
        period_label = 'Your income over the last 30 days.'

    max_amount = max((b['amount'] for b in buckets), default=0)
    chart_max = max(max_amount, 1000)
    for i, b in enumerate(buckets):
        pct = int((b['amount'] / chart_max) * 100) if chart_max > 0 else 0
        b['height_pct'] = max(pct, 6) if b['amount'] > 0 else 4
        b['display'] = _format_inr(b['amount'])
        b['is_peak'] = b['amount'] == max_amount and max_amount > 0
        b['is_latest'] = i == len(buckets) - 1

    period_total = (
        Earning.objects.filter(student=request.user, date__gte=start_date)
        .aggregate(s=Sum('amount'))['s']
        or Decimal('0')
    )

    my_applications = (
        Application.objects.filter(student=request.user)
        .select_related('job', 'job__employer', 'job__employer__profile')
        .order_by('-updated_at')
    )
    active_gigs = [
        a for a in my_applications if a.status in (Application.STATUS_IN_PROGRESS, Application.STATUS_ACCEPTED, Application.STATUS_SHORTLISTED, Application.STATUS_PENDING)
    ][:5]
    completed_count = my_applications.filter(status=Application.STATUS_COMPLETED).count()
    saved_job_ids = set(SavedJob.objects.filter(user=request.user).values_list('job_id', flat=True))
    applied_job_ids = set(my_applications.values_list('job_id', flat=True))

    # Skill-based recommendations
    user_skills = [s.lower() for s in profile.skill_list]
    open_jobs = Job.objects.filter(status=Job.STATUS_OPEN).exclude(id__in=applied_job_ids).select_related('employer', 'employer__profile')
    scored = []
    for job in open_jobs:
        job_skills = [s.lower() for s in job.skill_list]
        overlap = len(set(user_skills) & set(job_skills))
        scored.append((overlap, job.is_featured, job))
    scored.sort(key=lambda item: (item[0], item[1], item[2].created_at), reverse=True)
    recommended_jobs = [item[2] for item in scored[:3]]

    context = {
        'active_nav': 'dashboard',
        'profile': profile,
        'period': period,
        'period_label': period_label,
        'period_total_display': _format_inr(period_total),
        'chart_buckets': buckets,
        'chart_max_display': _format_inr(chart_max),
        'chart_mid_display': _format_inr(chart_max / 2),
        'active_gigs': active_gigs,
        'completed_count': completed_count,
        'saved_count': len(saved_job_ids),
        'saved_job_ids': saved_job_ids,
        'recommended_jobs': recommended_jobs,
    }
    return render(request, 'workbank/student_dashboard.html', context)


@login_required
def employer_dashboard(request):
    if request.user.profile.role != Profile.ROLE_EMPLOYER:
        return redirect('workbank:student_dashboard')

    profile = request.user.profile
    all_jobs = (
        Job.objects.filter(employer=request.user)
        .annotate(app_count=Count('applications'))
        .order_by('-created_at')
    )
    active_listings = [j for j in all_jobs if j.status == Job.STATUS_OPEN]
    other_listings = [j for j in all_jobs if j.status != Job.STATUS_OPEN]

    applications = (
        Application.objects.filter(job__employer=request.user)
        .select_related('job', 'student', 'student__profile')
        .order_by('-created_at')
    )
    pending_applications = [
        a for a in applications if a.status in (Application.STATUS_PENDING, Application.STATUS_SHORTLISTED, Application.STATUS_ACCEPTED, Application.STATUS_IN_PROGRESS)
    ]

    recent_reviews = Review.objects.filter(reviewee=request.user).select_related('reviewer', 'reviewer__profile', 'job')[:3]
    total_completed = applications.filter(status=Application.STATUS_COMPLETED).count()

    context = {
        'active_nav': 'dashboard',
        'profile': profile,
        'active_listings': active_listings,
        'active_listings_count': len(active_listings),
        'other_listings': other_listings,
        'pending_applications': pending_applications,
        'recent_reviews': recent_reviews,
        'total_completed': total_completed,
    }
    return render(request, 'workbank/employer_dashboard.html', context)


@login_required
@require_POST
def update_application_status(request, pk):
    app = get_object_or_404(Application.objects.select_related('job', 'student'), pk=pk, job__employer=request.user)
    new_status = request.POST.get('status')
    valid_statuses = dict(Application.STATUS_CHOICES).keys()
    if new_status in valid_statuses:
        old_status = app.status
        app.status = new_status
        app.save(update_fields=['status', 'updated_at'])

        if new_status == Application.STATUS_COMPLETED and old_status != Application.STATUS_COMPLETED:
            payout = app.job.compensation if app.job.payment_type == Job.PAY_FIXED else app.job.compensation * 15
            Earning.objects.create(
                student=app.student,
                job=app.job,
                amount=payout,
                description=f"Completed: {app.job.title}",
                date=timezone.localdate(),
            )
            messages.success(
                request,
                f"Marked {app.student.profile.full_name} as Completed and recorded {_format_inr(payout)} earnings!",
            )
        else:
            messages.success(
                request,
                f"Updated {app.student.profile.full_name}'s status to {app.get_status_display()}.",
            )
    return redirect('workbank:employer_dashboard')


@login_required
def my_profile(request):
    return redirect('workbank:profile_detail', user_id=request.user.id)


def profile_detail(request, user_id):
    target_user = get_object_or_404(User.objects.select_related('profile'), pk=user_id)
    profile = target_user.profile
    reviews = Review.objects.filter(reviewee=target_user).select_related('reviewer', 'reviewer__profile', 'job')
    is_self = request.user.is_authenticated and request.user == target_user

    employer_open_jobs = []
    if profile.role == Profile.ROLE_EMPLOYER:
        employer_open_jobs = Job.objects.filter(employer=target_user, status=Job.STATUS_OPEN)[:6]

    review_form = ReviewForm()
    message_form = MessageForm()

    context = {
        'active_nav': 'profile' if is_self else '',
        'target_user': target_user,
        'profile': profile,
        'reviews': reviews,
        'is_self': is_self,
        'employer_open_jobs': employer_open_jobs,
        'review_form': review_form,
        'message_form': message_form,
    }
    return render(request, 'workbank/profile.html', context)


@login_required
def edit_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('workbank:profile_detail', user_id=request.user.id)
    else:
        form = ProfileEditForm(instance=profile)

    return render(
        request,
        'workbank/edit_profile.html',
        {
            'active_nav': 'profile',
            'form': form,
            'profile': profile,
            'initial_skills': profile.skill_list,
        },
    )


@login_required
@require_POST
def add_review(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, 'You cannot review yourself.')
        return redirect('workbank:profile_detail', user_id=user_id)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.reviewer = request.user
        review.reviewee = target_user
        review.save()
        messages.success(request, 'Thanks for sharing your feedback!')
    else:
        messages.error(request, 'Please provide a rating (1–5) and a comment.')
    return redirect('workbank:profile_detail', user_id=user_id)


@login_required
def messages_inbox(request):
    user_msgs = Message.objects.filter(Q(sender=request.user) | Q(recipient=request.user)).select_related(
        'sender', 'sender__profile', 'recipient', 'recipient__profile', 'job'
    )

    partner_ids = []
    seen = set()
    for m in user_msgs.order_by('-created_at'):
        other_id = m.recipient_id if m.sender_id == request.user.id else m.sender_id
        if other_id not in seen:
            seen.add(other_id)
            partner_ids.append(other_id)

    selected_id = request.GET.get('with')
    active_partner = None
    if selected_id and selected_id.isdigit():
        active_partner = get_object_or_404(User.objects.select_related('profile'), pk=int(selected_id))
        if active_partner.id not in seen:
            partner_ids.insert(0, active_partner.id)
    elif partner_ids:
        active_partner = get_object_or_404(User.objects.select_related('profile'), pk=partner_ids[0])

    partners = []
    partner_map = {u.id: u for u in User.objects.filter(id__in=partner_ids).select_related('profile')}
    for pid in partner_ids:
        partner_user = partner_map.get(pid)
        if not partner_user:
            continue
        last_msg = (
            Message.objects.filter(
                Q(sender=request.user, recipient=partner_user) | Q(sender=partner_user, recipient=request.user)
            )
            .order_by('-created_at')
            .first()
        )
        unread = Message.objects.filter(sender=partner_user, recipient=request.user, is_read=False).count()
        partners.append({'user': partner_user, 'last_message': last_msg, 'unread': unread})

    thread_messages = []
    if active_partner:
        thread_messages = Message.objects.filter(
            Q(sender=request.user, recipient=active_partner) | Q(sender=active_partner, recipient=request.user)
        ).select_related('sender', 'sender__profile')
        Message.objects.filter(sender=active_partner, recipient=request.user, is_read=False).update(is_read=True)

    return render(
        request,
        'workbank/messages.html',
        {
            'active_nav': 'messages',
            'partners': partners,
            'active_partner': active_partner,
            'thread_messages': thread_messages,
            'form': MessageForm(),
        },
    )


@login_required
@require_POST
def send_message(request, user_id):
    recipient = get_object_or_404(User, pk=user_id)
    if recipient == request.user:
        messages.error(request, 'You cannot send a message to yourself.')
        return redirect('workbank:messages_inbox')

    form = MessageForm(request.POST)
    if form.is_valid():
        msg = form.save(commit=False)
        msg.sender = request.user
        msg.recipient = recipient
        job_id = request.POST.get('job_id')
        if job_id and job_id.isdigit():
            msg.job = Job.objects.filter(pk=int(job_id)).first()
        msg.save()
        messages.success(request, f'Message sent to {recipient.profile.full_name}.')
    else:
        messages.error(request, 'Message cannot be empty.')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect(f"{reverse('workbank:messages_inbox')}?with={recipient.id}")


def info_page(request, slug):
    pages = {
        'terms': {
            'title': 'Terms of Service',
            'subtitle': 'Clear guidelines for students and employers building on Work Bank.',
            'sections': [
                ('Curated Listings', 'Employers must post accurate compensation, realistic deadlines, and clear deliverable descriptions.'),
                ('Student Commitments', 'Students commit to honest portfolios, respectful communication, and timely delivery of accepted milestones.'),
                ('Fair Compensation', 'All completed projects should be paid promptly at the agreed hourly or fixed rate.'),
            ],
        },
        'privacy': {
            'title': 'Privacy Policy',
            'subtitle': 'Your academic and professional data belongs to you.',
            'sections': [
                ('What We Store', 'We store only the account, profile, listing, application, and messaging data needed to operate Work Bank.'),
                ('Visibility Controls', 'Public profiles display your chosen bio, skills, education, and reviews so employers can evaluate your fit.'),
                ('No Data Selling', 'Work Bank never sells student or employer contact information to third-party advertisers.'),
            ],
        },
        'help': {
            'title': 'Help Center',
            'subtitle': 'Quick answers for getting started as a student or employer.',
            'sections': [
                ('Applying for a Gig', 'Create a student account, complete your skills profile, browse open listings, and submit a tailored cover note with your portfolio link.'),
                ('Posting Work', 'Sign in as an employer, click Post Work, add skill chips and compensation, and publish immediately or save as a draft.'),
                ('Tracking Earnings', 'When an employer marks an application as Completed, the payout is automatically logged in your Student Dashboard chart.'),
            ],
        },
        'contact': {
            'title': 'Contact Support',
            'subtitle': 'Need a hand? Our student network team is here to help.',
            'sections': [
                ('Email Support', 'Reach us anytime at support@workbank.edu — typical response time is within one business day.'),
                ('Campus Partnerships', 'Universities and student clubs interested in verified badges can contact partnerships@workbank.edu.'),
            ],
        },
    }
    page = pages.get(slug)
    if not page:
        return redirect('workbank:landing')
    return render(request, 'workbank/info.html', {'page': page})
