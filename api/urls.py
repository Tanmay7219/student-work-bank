from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from . import views

router = DefaultRouter()
router.register(r'jobs', views.JobViewSet, basename='api-jobs')
router.register(r'applications', views.ApplicationViewSet, basename='api-applications')
router.register(r'profiles', views.ProfileViewSet, basename='api-profiles')
router.register(r'reviews', views.ReviewViewSet, basename='api-reviews')
router.register(r'messages', views.MessageViewSet, basename='api-messages')

urlpatterns = [
    # Auth & JWT
    path('auth/register/', views.RegisterAPIView.as_view(), name='api-register'),
    path('auth/login/', views.LoginAPIView.as_view(), name='api-login'),
    path('auth/logout/', views.LogoutAPIView.as_view(), name='api-logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='api-token-refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='api-token-verify'),
    path('auth/me/', views.MeAPIView.as_view(), name='api-me'),
    path('auth/change-password/', views.ChangePasswordAPIView.as_view(), name='api-change-password'),

    # Stats, Saved Jobs & Earnings
    path('stats/', views.StatsAPIView.as_view(), name='api-stats'),
    path('saved-jobs/', views.SavedJobListAPIView.as_view(), name='api-saved-jobs'),
    path('earnings/', views.EarningListAPIView.as_view(), name='api-earnings'),

    # CRUD Routers
    path('', include(router.urls)),
]
