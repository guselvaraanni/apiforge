from django.urls import path

from apps.developers.views import (
    AdminAccessCheckView,
    LoginView,
    ProfileView,
    RefreshView,
    RegisterView,
)

urlpatterns = [
    path("auth/register", RegisterView.as_view(), name="auth-register"),
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/refresh", RefreshView.as_view(), name="auth-refresh"),
    path("auth/profile", ProfileView.as_view(), name="auth-profile"),
    path("auth/admin-check", AdminAccessCheckView.as_view(), name="auth-admin-check"),
]
