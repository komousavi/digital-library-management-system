from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from .serializers import RegisterSerializer, UserProfileSerializer
from .permissions import IsAdminUserRole, IsOwnerOrAdmin

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    ثبت‌نام برای همه (عمومی) آزاد است.
    """
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    مشاهده و ویرایش پروفایل شخصی (فقط کاربر لاگین‌شده یا مدیر سیستم).
    """
    queryset = User.objects.all()
    permission_classes = (permissions.IsAuthenticated, IsOwnerOrAdmin)
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class AdminUserListView(generics.ListAPIView):
    """
    مشاهده لیست کل کاربران سیستم (فقط مخصوص مدیر کل ADMIN).
    """
    queryset = User.objects.all()
    permission_classes = (permissions.IsAuthenticated, IsAdminUserRole)
    serializer_class = UserProfileSerializer


class LogoutView(APIView):
    """
    خروج از حساب کاربری و ابطال توکن Refresh (اضافه شدن به لیست سیاه).
    """
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return Response(
                    {"detail": "ارسال توکن refresh الزامی است."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(
                {"detail": "با موفقیت از حساب کاربری خارج شدید."},
                status=status.HTTP_205_RESET_CONTENT
            )
        except Exception as e:
            return Response(
                {"detail": "توکن نامعتبر است یا قبلاً باطل شده است."},
                status=status.HTTP_400_BAD_REQUEST
            )
