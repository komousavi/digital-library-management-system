
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

from .serializers import RegisterSerializer, UserProfileSerializer
from .permissions import IsAdminUserRole, IsOwnerOrAdmin
from .services import ProfileService

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    Public user registration.
    """
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    Retrieve and update the authenticated user's own profile.
    """
    queryset = User.objects.all()
    permission_classes = (
        permissions.IsAuthenticated,
        IsOwnerOrAdmin,
    )
    serializer_class = UserProfileSerializer

    def get_object(self):
        # Always use the authenticated user's account.
        return ProfileService.get_profile(self.request.user)

    def perform_update(self, serializer):
        # Update profile through the service layer.
        updated_profile = ProfileService.update_profile(
            self.request.user,
            serializer.validated_data,
        )
        serializer.instance = updated_profile


class AdminUserListView(generics.ListAPIView):
    """
    List all users. ADMIN only.
    """
    queryset = User.objects.all()
    permission_classes = (
        permissions.IsAuthenticated,
        IsAdminUserRole,
    )
    serializer_class = UserProfileSerializer


class LogoutView(APIView):
    """
    Logout and blacklist the refresh token.
    """
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")

            if not refresh_token:
                return Response(
                    {"detail": "ارسال توکن refresh الزامی است."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response(
                {"detail": "با موفقیت از حساب کاربری خارج شدید."},
                status=status.HTTP_205_RESET_CONTENT,
            )

        except Exception:
            return Response(
                {"detail": "توکن نامعتبر است یا قبلاً باطل شده است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
