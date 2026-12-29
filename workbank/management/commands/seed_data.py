from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from workbank.models import Application, Earning, Job, Message, Profile, Review, SavedJob


class Command(BaseCommand):
    help = 'Seed the Work Bank database with realistic demo users, jobs, applications, earnings, and reviews.'

    def handle(self, *args, **options):
        today = timezone.localdate()

        def upsert_user(email, password, role, **profile_fields):
            user, created = User.objects.get_or_create(
                username=email,
                defaults={'email': email},
            )
            if created:
                user.set_password(password)
                user.save()
            profile = user.profile
            profile.role = role
            for key, value in profile_fields.items():
                setattr(profile, key, value)
            profile.save()
            return user

        # Admin account
        if not User.objects.filter(username='admin@workbank.edu').exists():
            admin_user = User.objects.create_superuser('admin@workbank.edu', 'admin@workbank.edu', 'admin123')
            admin_user.profile.display_name = 'Work Bank Admin'
            admin_user.profile.role = Profile.ROLE_EMPLOYER
            admin_user.profile.company_name = 'Work Bank'
            admin_user.profile.save()

        # Employers
        acme = upsert_user(
            'employer@workbank.edu',
            'employer123',
            Profile.ROLE_EMPLOYER,
            display_name='Acme Digital',
            company_name='Acme Digital',
            company_industry='Fintech Startup',
            headline='Fintech Startup',
            bio='We design clean, trustworthy financial tools built for the next generation of students and independent creators.',
            location='Bengaluru, IN',
            is_verified=True,
            company_website='https://acmedigital.example.com',
        )
        devcorp = upsert_user(
            'devcorp@workbank.edu',
            'devcorp123',
            Profile.ROLE_EMPLOYER,
            display_name='DevCorp Solutions',
            company_name='DevCorp Solutions',
            company_industry='Developer Tools',
            headline='Cloud & Developer Tools',
            bio='Developer-first engineering studio producing modern React ecosystems, documentation, and technical tutorials.',
            location='Mumbai, IN',
            is_verified=True,
            company_website='https://devcorp.example.com',
        )

        # Students
        alex = upsert_user(
            'student@workbank.edu',
            'student123',
            Profile.ROLE_STUDENT,
            display_name='Alex Rivera',
            headline='Data Science & Python, Junior',
            bio='Curious and deadline-driven student blending Python, analytics, and frontend engineering to help startups ship faster.',
            location='Pune, IN',
            is_verified=True,
            skills='Python, Excel, React, Data Analysis, Tutoring',
            education_school='Institute of Technology',
            education_degree='B.Tech Data Science',
            graduation_year='2027',
            coursework='Machine Learning, Data Structures, Database Systems, Web Development',
            availability_weekdays='Evenings Only',
            availability_weekends='Open Availability',
            max_hours_per_week=20,
            hourly_rate=Decimal('500.00'),
        )
        sarah = upsert_user(
            'sarah@workbank.edu',
            'sarah123',
            Profile.ROLE_STUDENT,
            display_name='Sarah Jenkins',
            headline='Computer Science Major, Junior',
            bio='I am a highly motivated Computer Science student with a passion for building robust web applications and thoughtful UI systems. I pride myself on clear communication and delivering quality work on time.',
            location='Bengaluru, IN',
            is_verified=True,
            skills='JavaScript, React, Tailwind CSS, UI Design, Figma, Node.js',
            education_school='University of Technology',
            education_degree='B.S. Computer Science',
            graduation_year='2026',
            coursework='Data Structures, Algorithms, Web Development, UI/UX Design',
            availability_weekdays='Evenings Only',
            availability_weekends='Open Availability',
            max_hours_per_week=20,
            hourly_rate=Decimal('650.00'),
            avatar_url='https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=400&auto=format&fit=crop&q=80',
        )
        michael = upsert_user(
            'michael@workbank.edu',
            'michael123',
            Profile.ROLE_STUDENT,
            display_name='Michael Chen',
            headline='Visual Design Student, Senior',
            bio='Detail-obsessed designer crafting social campaigns, brand kits, and editorial layouts for fast-moving teams.',
            location='Delhi, IN',
            is_verified=True,
            skills='Figma, Graphic Design, Adobe Creative Suite, Typography',
            education_school='National School of Design',
            education_degree='B.Des Visual Communication',
            graduation_year='2026',
            coursework='Typography, Brand Identity, Motion Design',
            hourly_rate=Decimal('550.00'),
            avatar_url='https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&auto=format&fit=crop&q=80',
        )
        anna = upsert_user(
            'anna@workbank.edu',
            'anna123',
            Profile.ROLE_STUDENT,
            display_name='Anna Larson',
            headline='Economics & Analytics Student',
            bio='Strong quantitative background with Excel modeling, data hygiene, and concise executive summaries.',
            location='Hyderabad, IN',
            is_verified=True,
            skills='Excel, Data Analysis, SQL, Admin, Writing',
            education_school='Central University of Economics',
            education_degree='B.A. Quantitative Economics',
            graduation_year='2027',
            coursework='Econometrics, Statistics, Financial Accounting',
            hourly_rate=Decimal('400.00'),
        )

        # Jobs
        jobs_spec = [
            {
                'employer': acme,
                'title': 'Junior UI/UX Designer',
                'category': Job.CATEGORY_DESIGN,
                'description': (
                    'We are looking for a hungry, detail-oriented Junior UI/UX Designer to help us revamp our core onboarding flow. '
                    "You won't just be pushing pixels; you'll be actively participating in user research synthesis and wireframing before moving to high-fidelity designs.\n\n"
                    'This is a fantastic opportunity for a student or recent grad looking to add a shipped, impactful project to their portfolio.'
                ),
                'skills_required': 'Figma, UI Design, Prototyping, Research',
                'location': 'Remote / Async',
                'work_mode': Job.WORK_REMOTE,
                'duration': 'Project-Based (2-4 Weeks)',
                'compensation': Decimal('650.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=14),
                'status': Job.STATUS_OPEN,
                'is_featured': True,
                'requirements': [
                    {'icon': 'design_services', 'title': 'Figma Fluency', 'desc': 'Strong understanding of Auto Layout, components, and variables.'},
                    {'icon': 'psychology', 'title': 'UX Thinking', 'desc': 'Ability to articulate design decisions based on user needs.'},
                    {'icon': 'forum', 'title': 'Clear Communicator', 'desc': 'Comfortable presenting work asynchronously via Loom or Slack.'},
                    {'icon': 'inventory_2', 'title': 'Portfolio', 'desc': 'At least 2 case studies showing end-to-end process.'},
                ],
                'milestones': [
                    {'phase': 'Week 1', 'title': 'Research & Wireframes', 'desc': 'Audit existing flow, competitive analysis, and low-fidelity structural maps.', 'done': True},
                    {'phase': 'Week 2–3', 'title': 'High-Fidelity Design', 'desc': 'Applying visual language, component creation, and prototyping.', 'done': False},
                ],
            },
            {
                'employer': devcorp,
                'title': 'Technical Blog Writer - React Ecosystem',
                'category': Job.CATEGORY_CONTENT,
                'description': (
                    'Seeking a computer science student to write in-depth technical tutorials covering React, Next.js, and modern state management. '
                    'Must be able to explain complex concepts with clarity and provide working code snippets.'
                ),
                'skills_required': 'Content Creation, React, Writing, JavaScript',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': 'Ongoing (10 hrs/week)',
                'compensation': Decimal('800.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=6),
                'status': Job.STATUS_OPEN,
                'is_featured': True,
            },
            {
                'employer': acme,
                'title': 'Social Media Graphics Creator',
                'category': Job.CATEGORY_DESIGN,
                'description': (
                    'Create engaging visual assets for Instagram and LinkedIn campaigns. We provide the copy and brand guidelines; '
                    'you provide the creative execution. Perfect for design students building a portfolio.'
                ),
                'skills_required': 'Graphic Design, Figma, Typography',
                'location': 'Hybrid (Mumbai)',
                'work_mode': Job.WORK_HYBRID,
                'duration': '3 Weeks',
                'compensation': Decimal('450.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=5),
                'status': Job.STATUS_OPEN,
                'is_featured': False,
            },
            {
                'employer': acme,
                'title': 'Data Cleanup & Organization',
                'category': Job.CATEGORY_DATA,
                'description': (
                    'Short-term project (est. 15 hours) to clean and format customer databases in Excel and Python. '
                    'Attention to detail is paramount. Flexible hours, ideal for a student schedule.'
                ),
                'skills_required': 'Python, Excel, Data Analysis, Admin',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': 'Est. 15 Hours',
                'compensation': Decimal('350.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=4),
                'status': Job.STATUS_OPEN,
                'is_featured': False,
            },
            {
                'employer': devcorp,
                'title': 'Frontend Web Update',
                'category': Job.CATEGORY_WEB,
                'description': (
                    'Refresh our campus partner landing page with responsive Tailwind CSS components, accessible form controls, '
                    'and lightweight interactive states. Clean semantic HTML and Git workflow required.'
                ),
                'skills_required': 'React, Tailwind CSS, JavaScript, Web Development',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': 'Fixed Sprint (1 Week)',
                'compensation': Decimal('8500.00'),
                'payment_type': Job.PAY_FIXED,
                'deadline': today + timedelta(days=10),
                'status': Job.STATUS_OPEN,
                'is_featured': False,
            },
            {
                'employer': devcorp,
                'title': 'Research Assistant — Python Analytics',
                'category': Job.CATEGORY_TUTORING,
                'description': (
                    'Assist our product research team with compiling survey datasets, running summary statistics in Python, '
                    'and preparing clean visual takeaways for quarterly reviews.'
                ),
                'skills_required': 'Python, Data Analysis, Research',
                'location': 'Hybrid (Bengaluru)',
                'work_mode': Job.WORK_HYBRID,
                'duration': 'Est. 10 hrs/week',
                'compensation': Decimal('500.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=20),
                'status': Job.STATUS_OPEN,
                'is_featured': False,
            },
            {
                'employer': devcorp,
                'title': 'Tutor: Intro to Comp Sci',
                'category': Job.CATEGORY_TUTORING,
                'description': (
                    'Looking for a patient peer tutor for CS101 concepts including basic algorithms, recursion, '
                    'and clean Python syntax. Sessions are held online in 1-hour blocks.'
                ),
                'skills_required': 'Tutoring, Python, Algorithms',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': 'Flexible Weekly',
                'compensation': Decimal('550.00'),
                'payment_type': Job.PAY_HOURLY,
                'deadline': today + timedelta(days=18),
                'status': Job.STATUS_OPEN,
                'is_featured': False,
            },
            {
                'employer': acme,
                'title': 'Product Documentation Refresh (Draft)',
                'category': Job.CATEGORY_WRITING,
                'description': 'Draft listing for reorganizing help center guides and onboarding checklists for new student users.',
                'skills_required': 'Writing, Content Creation',
                'location': 'Remote',
                'work_mode': Job.WORK_REMOTE,
                'duration': '2 Weeks',
                'compensation': Decimal('6000.00'),
                'payment_type': Job.PAY_FIXED,
                'deadline': today + timedelta(days=25),
                'status': Job.STATUS_DRAFT,
                'is_featured': False,
            },
        ]

        jobs_by_title = {}
        for spec in jobs_spec:
            job, _ = Job.objects.get_or_create(
                employer=spec['employer'],
                title=spec['title'],
                defaults=spec,
            )
            jobs_by_title[job.title] = job

        # Applications
        apps_spec = [
            (jobs_by_title['Research Assistant — Python Analytics'], alex, Application.STATUS_IN_PROGRESS, 'Experienced with pandas, numpy, and clear visual reporting.'),
            (jobs_by_title['Frontend Web Update'], alex, Application.STATUS_ACCEPTED, 'Happy to build clean responsive sections using Tailwind CSS.'),
            (jobs_by_title['Junior UI/UX Designer'], michael, Application.STATUS_PENDING, 'I have 3 onboarding case studies in Figma ready to share.'),
            (jobs_by_title['Data Cleanup & Organization'], anna, Application.STATUS_PENDING, 'Strong Excel modeling and automation experience from coursework.'),
            (jobs_by_title['Junior UI/UX Designer'], sarah, Application.STATUS_SHORTLISTED, 'Built design systems in Figma and shipped React interfaces.'),
            (jobs_by_title['Technical Blog Writer - React Ecosystem'], sarah, Application.STATUS_COMPLETED, 'Published 6 deep-dive tutorials on React hooks and state.'),
            (jobs_by_title['Social Media Graphics Creator'], michael, Application.STATUS_COMPLETED, 'Created campaign visuals across Instagram and LinkedIn.'),
        ]
        for job, student, status, note in apps_spec:
            Application.objects.get_or_create(
                job=job,
                student=student,
                defaults={
                    'status': status,
                    'cover_note': note,
                    'portfolio_url': f'https://portfolio.example.com/{student.first_name.lower() or student.username.split("@")[0]}',
                },
            )

        # Saved jobs for Alex
        SavedJob.objects.get_or_create(user=alex, job=jobs_by_title['Data Cleanup & Organization'])
        SavedJob.objects.get_or_create(user=alex, job=jobs_by_title['Tutor: Intro to Comp Sci'])

        # Earnings for Alex (last 5 weeks + earlier this year)
        if not Earning.objects.filter(student=alex).exists():
            earning_rows = [
                (today - timedelta(days=30), Decimal('2400.00'), 'CSV Automation Script'),
                (today - timedelta(days=23), Decimal('6800.00'), 'SQL Reporting Dashboard'),
                (today - timedelta(days=16), Decimal('4500.00'), 'Python Tutoring Sessions'),
                (today - timedelta(days=9), Decimal('3600.00'), 'Dataset Validation Sprint'),
                (today - timedelta(days=2), Decimal('9200.00'), 'Research Assistant Milestone'),
            ]
            for d, amt, desc in earning_rows:
                Earning.objects.create(student=alex, amount=amt, description=desc, date=d)

        # Reviews
        if not Review.objects.filter(reviewee=sarah).exists():
            Review.objects.create(
                reviewer=devcorp,
                reviewee=sarah,
                job=jobs_by_title['Technical Blog Writer - React Ecosystem'],
                rating=5,
                title='Frontend Development Project',
                comment='Sarah was fantastic to work with. She delivered the components ahead of schedule and the code quality was excellent. Highly recommend!',
            )
            Review.objects.create(
                reviewer=acme,
                reviewee=sarah,
                job=jobs_by_title['Junior UI/UX Designer'],
                rating=5,
                title='Website Redesign',
                comment='Very professional and communicative. Helped us modernize our onboarding presence significantly.',
            )

        if not Review.objects.filter(reviewee=acme).exists():
            Review.objects.create(
                reviewer=michael,
                reviewee=acme,
                job=jobs_by_title['Social Media Graphics Creator'],
                rating=5,
                title='Great communication!',
                comment='The project requirements were very clear and they were quick to respond to questions.',
            )
            Review.objects.create(
                reviewer=sarah,
                reviewee=acme,
                job=jobs_by_title['Junior UI/UX Designer'],
                rating=5,
                title='Smooth process',
                comment='Payment was prompt and the onboarding material was top notch.',
            )

        if not Review.objects.filter(reviewee=alex).exists():
            Review.objects.create(
                reviewer=devcorp,
                reviewee=alex,
                job=jobs_by_title['Research Assistant — Python Analytics'],
                rating=5,
                title='Insightful data cleanup',
                comment='Alex quickly structured our messy CSV files and delivered crisp summary insights.',
            )

        # Starter message thread
        if not Message.objects.exists():
            Message.objects.create(
                sender=acme,
                recipient=alex,
                job=jobs_by_title['Data Cleanup & Organization'],
                body='Hi Alex! We loved your Python analytics profile. Feel free to apply if you have availability this week.',
            )
            Message.objects.create(
                sender=alex,
                recipient=acme,
                job=jobs_by_title['Data Cleanup & Organization'],
                body='Thanks for reaching out! I have 15+ hours open this week and can share a sample notebook.',
            )

        self.stdout.write(self.style.SUCCESS('Seeded Work Bank demo data successfully!'))
