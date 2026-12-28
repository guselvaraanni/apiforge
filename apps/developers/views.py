from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.developers.permissions import IsAdminRole
from apps.developers.serializers import (
    DeveloperProfileSerializer,
    LoginSerializer,
    RegisterSerializer,
)
from apps.developers.services import issue_token_pair, register_developer
from apps.developers.throttling import LoginRateThrottle


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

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

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        payload = issue_token_pair(user)
        payload["user"] = DeveloperProfileSerializer(user).data
        return Response(payload, status=status.HTTP_200_OK)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(DeveloperProfileSerializer(request.user).data)


class AdminAccessCheckView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "message": "Administrator access granted.",
            }
        )
