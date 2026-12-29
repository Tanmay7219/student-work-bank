from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Application, Earning, Job, Message, Profile, Review, SavedJob


class WorkBankTests(TestCase):
    def setUp(self):
        self.employer = User.objects.create_user(username='emp@test.edu', email='emp@test.edu', password='password123')
        self.employer.profile.role = Profile.ROLE_EMPLOYER
        self.employer.profile.company_name = 'Acme Labs'
        self.employer.profile.display_name = 'Acme Labs'
        self.employer.profile.save()

        self.student = User.objects.create_user(username='stu@test.edu', email='stu@test.edu', password='password123')
        self.student.profile.role = Profile.ROLE_STUDENT
        self.student.profile.display_name = 'Jamie Lee'
        self.student.profile.skills = 'Python, React'
        self.student.profile.save()

        self.job = Job.objects.create(
            employer=self.employer,
            title='React Dashboard Build',
            category=Job.CATEGORY_WEB,
            description='Build a clean dashboard component.',
            skills_required='React, Tailwind CSS',
            compensation=Decimal('5000.00'),
            payment_type=Job.PAY_FIXED,
            deadline=timezone.localdate() + timedelta(days=5),
            status=Job.STATUS_OPEN,
            is_featured=True,
        )

    def test_public_pages_render(self):
        for url in [
            reverse('workbank:landing'),
            reverse('workbank:login'),
            reverse('workbank:register'),
            reverse('workbank:job_list'),
            reverse('workbank:job_detail', args=[self.job.pk]),
            reverse('workbank:profile_detail', args=[self.student.pk]),
            reverse('workbank:profile_detail', args=[self.employer.pk]),
            reverse('workbank:info_page', args=['terms']),
            reverse('workbank:info_page', args=['privacy']),
            reverse('workbank:info_page', args=['help']),
            reverse('workbank:info_page', args=['contact']),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Failed on {url}')

    def test_register_and_role_dashboard_routing(self):
        resp = self.client.post(
            reverse('workbank:register'),
            {
                'role': 'employer',
                'full_name': 'Nova Studio',
                'email': 'nova@studio.com',
                'password': 'password123',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Nova Studio')
        self.assertRedirects(resp, reverse('workbank:employer_dashboard'))

    def test_job_filtering(self):
        Job.objects.create(
            employer=self.employer,
            title='Excel Data Entry',
            category=Job.CATEGORY_DATA,
            description='Clean spreadsheets.',
            compensation=Decimal('300.00'),
            payment_type=Job.PAY_HOURLY,
            deadline=timezone.localdate() + timedelta(days=25),
            status=Job.STATUS_OPEN,
        )
        resp = self.client.get(reverse('workbank:job_list'), {'category': Job.CATEGORY_WEB, 'deadline': '7'})
        self.assertContains(resp, 'React Dashboard Build')
        self.assertNotContains(resp, 'Excel Data Entry')

        resp = self.client.get(reverse('workbank:job_list'), {'q': 'Excel'})
        self.assertContains(resp, 'Excel Data Entry')
        self.assertNotContains(resp, 'React Dashboard Build')

    def test_student_apply_save_and_employer_complete_creates_earning(self):
        self.client.force_login(self.student)

        # Save job
        resp = self.client.post(reverse('workbank:toggle_save_job', args=[self.job.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(SavedJob.objects.filter(user=self.student, job=self.job).exists())

        # Apply
        resp = self.client.post(
            reverse('workbank:apply_job', args=[self.job.pk]),
            {'cover_note': 'I love React!', 'portfolio_url': 'https://example.com'},
        )
        self.assertEqual(resp.status_code, 302)
        app = Application.objects.get(job=self.job, student=self.student)
        self.assertEqual(app.status, Application.STATUS_PENDING)

        # Student dashboard renders
        dash = self.client.get(reverse('workbank:student_dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'React Dashboard Build')
        self.assertContains(dash, 'Earning Summary')

        # Employer marks completed -> auto-creates Earning
        self.client.force_login(self.employer)
        self.client.post(
            reverse('workbank:update_application_status', args=[app.pk]),
            {'status': Application.STATUS_COMPLETED},
        )
        app.refresh_from_db()
        self.assertEqual(app.status, Application.STATUS_COMPLETED)
        self.assertEqual(Earning.objects.filter(student=self.student, job=self.job).count(), 1)
        self.assertEqual(Earning.objects.get(student=self.student, job=self.job).amount, Decimal('5000.00'))

    def test_post_job_draft_and_publish(self):
        self.client.force_login(self.employer)
        resp = self.client.post(
            reverse('workbank:post_job'),
            {
                'title': 'UI Design Sprint',
                'category': Job.CATEGORY_DESIGN,
                'description': 'Design 4 mobile screens.',
                'skills_required': 'Figma, UI Design',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': '1 Week',
                'compensation': '7500',
                'payment_type': Job.PAY_FIXED,
                'action': 'publish',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'UI Design Sprint')
        self.assertTrue(Job.objects.filter(title='UI Design Sprint', status=Job.STATUS_OPEN).exists())

    def test_profile_edit_review_and_messaging(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse('workbank:edit_profile'),
            {
                'display_name': 'Jamie Updated',
                'headline': 'Full Stack Student',
                'bio': 'Building Django & React apps.',
                'location': 'Mumbai, IN',
                'skills': 'Python, Django, React',
                'max_hours_per_week': 15,
                'hourly_rate': '600',
                'availability_weekdays': 'Evenings',
                'availability_weekends': 'Open',
            },
            follow=True,
        )
        self.assertContains(resp, 'Jamie Updated')

        # Message employer
        resp = self.client.post(
            reverse('workbank:send_message', args=[self.employer.pk]),
            {'body': 'Hello from Jamie!'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Hello from Jamie!')
        self.assertTrue(Message.objects.filter(sender=self.student, recipient=self.employer).exists())

        # Review employer
        resp = self.client.post(
            reverse('workbank:add_review', args=[self.employer.pk]),
            {'rating': 5, 'title': 'Smooth hiring', 'comment': 'Clear brief and prompt replies.'},
            follow=True,
        )
        self.assertContains(resp, 'Smooth hiring')
        self.assertTrue(Review.objects.filter(reviewer=self.student, reviewee=self.employer).exists())
