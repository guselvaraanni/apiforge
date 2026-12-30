from django.urls import path

from apps.developers.views import (
    LoginView,
    LogoutView,
    ProfileView,
    RefreshView,
    UserListView,
)

urlpatterns = [
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/refresh", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("auth/profile", ProfileView.as_view(), name="auth-profile"),
    path("users", UserListView.as_view(), name="user-list"),
]
