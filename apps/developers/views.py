from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.analytics.audit import audit
from apps.developers.permissions import IsAdmin
from apps.developers.serializers import (
    CreateUserSerializer,
    DeveloperProfileSerializer,
    LoginResponseSerializer,
    LoginSerializer,
    LogoutSerializer,
)
from apps.developers.services import (
    create_user,
    issue_token_pair,
    logout_user,
    visible_users,
)
from apps.developers.throttling import LoginRateThrottle
from config.openapi import error_responses


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    @extend_schema(
        summary="Log in and receive a JWT pair",
        auth=[],
        request=LoginSerializer,
        responses={200: LoginResponseSerializer, **error_responses(400, 401, 429)},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        payload = issue_token_pair(user)
        payload["user"] = DeveloperProfileSerializer(user).data
        return Response(payload, status=status.HTTP_200_OK)


@extend_schema(summary="Exchange a refresh token for a new access token")
class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []


class LogoutView(APIView):
    # The refresh token is enough, so logout works after the access token expires.
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Log out by cancelling a refresh token",
        request=LogoutSerializer,
        responses={200: None, **error_responses(400)},
    )
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        logout_user(serializer.validated_data["refresh"])
        return Response({"message": "Logged out."})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Show the logged-in account",
        responses={200: DeveloperProfileSerializer, **error_responses(401)},
    )
    def get(self, request):
        return Response(DeveloperProfileSerializer(request.user).data)


class UserListView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        summary="List users (super admins see all, app admins see their own app)",
        responses={200: DeveloperProfileSerializer(many=True), **error_responses(401, 403)},
    )
    def get(self, request):
        users = visible_users(request.user)
        return Response(DeveloperProfileSerializer(users, many=True).data)

    @extend_schema(
        summary="Create a user",
        description="Super admins create app admins. App admins create viewers.",
        request=CreateUserSerializer,
        responses={201: DeveloperProfileSerializer, **error_responses(400, 401, 403)},
    )
    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = create_user(request.user, **serializer.validated_data)
        audit(request.user, user.client_app, "user.created", f"{user.email} ({user.role})")
        return Response(
            DeveloperProfileSerializer(user).data, status=status.HTTP_201_CREATED
        )
