from django.urls import path

from . import views

app_name = 'workbank'

urlpatterns = [
    path('', views.landing, name='landing'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    path('jobs/', views.job_list, name='job_list'),
    path('jobs/post/', views.post_job, name='post_job'),
    path('jobs/<int:pk>/', views.job_detail, name='job_detail'),
    path('jobs/<int:pk>/edit/', views.edit_job, name='edit_job'),
    path('jobs/<int:pk>/apply/', views.apply_job, name='apply_job'),
    path('jobs/<int:pk>/save/', views.toggle_save_job, name='toggle_save_job'),
    path('jobs/<int:pk>/status/', views.toggle_job_status, name='toggle_job_status'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/employer/', views.employer_dashboard, name='employer_dashboard'),
    path('applications/<int:pk>/status/', views.update_application_status, name='update_application_status'),

    path('profile/', views.my_profile, name='my_profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/<int:user_id>/', views.profile_detail, name='profile_detail'),
    path('profile/<int:user_id>/review/', views.add_review, name='add_review'),

    path('messages/', views.messages_inbox, name='messages_inbox'),
    path('messages/send/<int:user_id>/', views.send_message, name='send_message'),

    path('info/<slug:slug>/', views.info_page, name='info_page'),
]
