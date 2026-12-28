from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.developers.permissions import IsAdminRole
from apps.developers.serializers import (
    DeveloperProfileSerializer,
    LoginResponseSerializer,
    LoginSerializer,
    RegisterSerializer,
)
from apps.developers.services import issue_token_pair, register_developer
from apps.developers.throttling import LoginRateThrottle
from config.openapi import error_responses


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Register a developer account",
        request=RegisterSerializer,
        responses={201: DeveloperProfileSerializer, **error_responses(400)},
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        developer = register_developer(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            full_name=serializer.validated_data["full_name"],
        )
        return Response(
            DeveloperProfileSerializer(developer).data,
            status=status.HTTP_201_CREATED,
        )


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


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Show the logged-in account",
        responses={200: DeveloperProfileSerializer, **error_responses(401)},
    )
    def get(self, request):
        return Response(DeveloperProfileSerializer(request.user).data)


class AdminAccessCheckView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(
        summary="Confirm administrator access",
        responses={
            200: inline_serializer(
                "AdminCheckResponse",
                {"status": serializers.CharField(), "message": serializers.CharField()},
            ),
            **error_responses(401, 403),
        },
    )
    def get(self, request):
        return Response(
            {
                "status": "ok",
                "message": "Administrator access granted.",
            }
        )
