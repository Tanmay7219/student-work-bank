from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from workbank.models import Application, Earning, Job, Message, Profile, Review


class WorkBankAPITests(APITestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username='emp@api.edu', email='emp@api.edu', password='StrongPassword123!'
        )
        self.employer.profile.role = Profile.ROLE_EMPLOYER
        self.employer.profile.company_name = 'API Corp'
        self.employer.profile.display_name = 'API Corp'
        self.employer.profile.save()

        self.student = User.objects.create_user(
            username='stu@api.edu', email='stu@api.edu', password='StrongPassword123!'
        )
        self.student.profile.role = Profile.ROLE_STUDENT
        self.student.profile.display_name = 'Alex API'
        self.student.profile.skills = 'Python, Django, React'
        self.student.profile.save()

        self.job = Job.objects.create(
            employer=self.employer,
            title='Build REST API Endpoints',
            category=Job.CATEGORY_WEB,
            description='Create secure DRF endpoints with tests.',
            skills_required='Python, Django',
            compensation=Decimal('6000.00'),
            payment_type=Job.PAY_FIXED,
            deadline=timezone.localdate() + timedelta(days=7),
            status=Job.STATUS_OPEN,
            is_featured=True,
        )

    def _auth(self, email, password='StrongPassword123!'):
        resp = self.client.post(reverse('api-login'), {'email': email, 'password': password}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        access = resp.data['tokens']['access']
        refresh = resp.data['tokens']['refresh']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        return access, refresh

    def test_register_login_me_refresh_logout_jwt(self):
        reg = self.client.post(
            reverse('api-register'),
            {
                'role': 'student',
                'full_name': 'New Student',
                'email': 'newstu@api.edu',
                'password': 'StrongPassword123!',
            },
            format='json',
        )
        self.assertEqual(reg.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', reg.data['tokens'])
        self.assertIn('refresh', reg.data['tokens'])

        access, refresh = self._auth('newstu@api.edu')
        me = self.client.get(reverse('api-me'))
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data['full_name'], 'New Student')

        # Change password
        ch = self.client.post(
            reverse('api-change-password'),
            {'old_password': 'StrongPassword123!', 'new_password': 'EvenNewerPassword456!'},
            format='json',
        )
        self.assertEqual(ch.status_code, status.HTTP_200_OK)

        # Refresh token
        self.client.credentials()
        ref = self.client.post(reverse('api-token-refresh'), {'refresh': refresh}, format='json')
        self.assertEqual(ref.status_code, status.HTTP_200_OK)
        self.assertIn('access', ref.data)

        # Logout (blacklist rotated refresh token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {ref.data['access']}")
        out = self.client.post(reverse('api-logout'), {'refresh': ref.data['refresh']}, format='json')
        self.assertEqual(out.status_code, status.HTTP_200_OK)

    def test_stats_and_job_filtering(self):
        stats = self.client.get(reverse('api-stats'))
        self.assertEqual(stats.status_code, status.HTTP_200_OK)
        self.assertEqual(stats.data['open_jobs_count'], 1)
        self.assertIsNotNone(stats.data['featured_job'])

        listing = self.client.get(reverse('api-jobs-list'), {'q': 'REST API'})
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data['count'], 1)

    def test_rbac_and_full_job_crud(self):
        # Student cannot create a job
        self._auth('stu@api.edu')
        forbidden = self.client.post(
            reverse('api-jobs-list'),
            {
                'title': 'Unauthorized Job',
                'category': Job.CATEGORY_WEB,
                'description': 'Should fail.',
                'compensation': '1000',
                'payment_type': Job.PAY_FIXED,
            },
            format='json',
        )
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Employer creates, edits, and deletes a job
        self._auth('emp@api.edu')
        created = self.client.post(
            reverse('api-jobs-list'),
            {
                'title': 'UI Polish Sprint',
                'category': Job.CATEGORY_DESIGN,
                'description': 'Refine cards and typography.',
                'compensation': '4500',
                'payment_type': Job.PAY_FIXED,
                'status': Job.STATUS_OPEN,
            },
            format='json',
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        job_id = created.data['id']

        updated = self.client.patch(
            reverse('api-jobs-detail', args=[job_id]),
            {'title': 'UI Polish Sprint v2'},
            format='json',
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data['title'], 'UI Polish Sprint v2')

        deleted = self.client.delete(reverse('api-jobs-detail', args=[job_id]))
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)

    def test_apply_bookmark_complete_and_earnings(self):
        self._auth('stu@api.edu')

        # Save/unsave job
        save = self.client.post(reverse('api-jobs-toggle-save', args=[self.job.id]))
        self.assertEqual(save.status_code, status.HTTP_201_CREATED)
        self.assertTrue(save.data['saved'])

        saved_list = self.client.get(reverse('api-saved-jobs'))
        self.assertEqual(saved_list.data['count'], 1)

        # Apply
        apply_resp = self.client.post(
            reverse('api-applications-list'),
            {'job': self.job.id, 'cover_note': 'Ready to build!', 'portfolio_url': 'https://example.com'},
            format='json',
        )
        self.assertEqual(apply_resp.status_code, status.HTTP_201_CREATED)
        app_id = apply_resp.data['id']

        # Employer marks completed -> auto-creates Earning
        self._auth('emp@api.edu')
        patch_resp = self.client.patch(
            reverse('api-applications-detail', args=[app_id]),
            {'status': Application.STATUS_COMPLETED},
            format='json',
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Earning.objects.filter(student=self.student, job=self.job).count(), 1)

        # Student sees earnings summary
        self._auth('stu@api.edu')
        earn = self.client.get(reverse('api-earnings'), {'period': '30d'})
        self.assertEqual(earn.status_code, status.HTTP_200_OK)
        self.assertEqual(earn.data['all_time_total'], 6000.0)
        self.assertEqual(len(earn.data['buckets']), 5)

    def test_profiles_reviews_and_messages(self):
        self._auth('stu@api.edu')

        # Cannot self-review
        self_rev = self.client.post(
            reverse('api-reviews-list'),
            {'reviewee': self.student.id, 'rating': 5, 'comment': 'Self praise'},
            format='json',
        )
        self.assertEqual(self_rev.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid review of employer
        rev = self.client.post(
            reverse('api-reviews-list'),
            {'reviewee': self.employer.id, 'rating': 5, 'title': 'Great team', 'comment': 'Prompt feedback.'},
            format='json',
        )
        self.assertEqual(rev.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)

        # Edit own profile
        prof = self.client.patch(
            reverse('api-profiles-detail', args=[self.student.id]),
            {'headline': 'Senior Backend Student'},
            format='json',
        )
        self.assertEqual(prof.status_code, status.HTTP_200_OK)
        self.assertEqual(prof.data['headline'], 'Senior Backend Student')

        # Send message & verify threads
        msg = self.client.post(
            reverse('api-messages-list'),
            {'recipient': self.employer.id, 'body': 'Excited to collaborate!'},
            format='json',
        )
        self.assertEqual(msg.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Message.objects.count(), 1)

        self._auth('emp@api.edu')
        threads = self.client.get(reverse('api-messages-threads'))
        self.assertEqual(threads.status_code, status.HTTP_200_OK)
        self.assertEqual(len(threads.data), 1)
        self.assertEqual(threads.data[0]['unread_count'], 1)

        mark = self.client.post(reverse('api-messages-mark-read', args=[self.student.id]))
        self.assertEqual(mark.status_code, status.HTTP_200_OK)
        self.assertEqual(mark.data['marked_read'], 1)
