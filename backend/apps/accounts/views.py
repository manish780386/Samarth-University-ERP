from django.conf import settings
from django.db.models import Q
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjValidationError
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.core.roles import ADMIN, HOD
from apps.core.viewsets import BaseViewSet, FieldFilterBackend

from .models import AuditLog, User
from .serializers import AuditLogSerializer, LoginSerializer, MeSerializer, UserSerializer


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_scope = "login"
    from rest_framework.throttling import ScopedRateThrottle

    throttle_classes = [ScopedRateThrottle]


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        s = MeSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old, new = request.data.get("old_password", ""), request.data.get("new_password", "")
        if not request.user.check_password(old):
            return Response({"old_password": ["Current password is incorrect."]}, status=400)
        try:
            validate_password(new, request.user)
        except DjValidationError as e:
            return Response({"new_password": list(e.messages)}, status=400)
        request.user.set_password(new)
        request.user.save()
        return Response({"detail": "Password changed."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginView.throttle_classes[0]]
    throttle_scope = "login"

    def post(self, request):
        email = (request.data.get("email") or "").strip()
        for user in User.objects.filter(email__iexact=email, is_active=True) if email else []:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
            send_mail("Reset your ERP password", f"Hello {user.get_full_name() or user.username},\n\nReset your password: {link}\n",
                      settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
        return Response({"detail": "If that email is registered, a reset link has been sent."})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(request.data.get("uid", ""))))
        except Exception:
            return Response({"detail": "Invalid link."}, status=400)
        if not default_token_generator.check_token(user, request.data.get("token", "")):
            return Response({"detail": "This link has expired or is invalid."}, status=400)
        try:
            validate_password(request.data.get("password", ""), user)
        except DjValidationError as e:
            return Response({"password": list(e.messages)}, status=400)
        user.set_password(request.data["password"])
        user.save()
        return Response({"detail": "Password updated. You can sign in now."})


class UserViewSet(BaseViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    read_roles = [ADMIN, HOD]
    write_roles = [ADMIN]
    dept_path = "department"
    search_fields = ["username", "first_name", "last_name", "email"]
    ordering = ("username",)

    action_roles = {"directory": "*"}

    @action(detail=False, methods=["get"])
    def directory(self, request):
        """Minimal name list for pickers (e.g. library member, faculty). Staff only."""
        if request.user.role == "STUDENT":
            return Response([], status=403)
        qs = User.objects.filter(is_active=True)
        if request.query_params.get("role"):
            qs = qs.filter(role__in=request.query_params["role"].split(","))
        q = request.query_params.get("search")
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
        return Response([{"id": u.id, "label": str(u), "role": u.role} for u in qs.order_by("first_name")[:500]])

    @action(detail=True, methods=["post"])
    def set_password(self, request, pk=None):
        user = self.get_object()
        pwd = request.data.get("password") or settings.DEFAULT_NEW_USER_PASSWORD
        user.set_password(pwd)
        user.save()
        return Response({"detail": "Password updated."})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user")
    serializer_class = AuditLogSerializer
    filter_backends = [FieldFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["model", "object_repr", "user__username"]
    from apps.core.permissions import RolePermission

    permission_classes = [RolePermission]
    read_roles = [ADMIN]
    write_roles = [ADMIN]
