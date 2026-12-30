import hashlib
import logging
import secrets
from datetime import date, datetime, timedelta, timezone

import bcrypt
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.http import HttpResponse
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView, exception_handler as drf_exception_handler
from jose import jwt

from .models import PasswordResetToken, RefreshToken, Source, Supplement, User
from .serializers import LoginSerializer, PasswordResetSerializer, RegisterSerializer, ServingAdjustmentSerializer, SourceSerializer, SupplementSerializer, UserSerializer
from .services import run_low_stock_check

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    request = context.get("request")
    if response is not None and request is not None:
        route = getattr(getattr(request, "resolver_match", None), "route", "unknown")
        logger.log(
            logging.WARNING if response.status_code < 500 else logging.ERROR,
            "api_request_failed",
            extra={
                "event": "api_request_failed",
                "request_id": getattr(request, "request_id", "unknown"),
                "route": route,
                "method": request.method,
                "status": response.status_code,
                "error_type": type(exc).__name__,
            },
        )
    return response


class AuthThrottle(SimpleRateThrottle):
    scope = "auth"

    def get_cache_key(self, request, view):
        if not self.get_rate():
            return None
        ident = f"{self.get_ident(request)}:{view.__class__.__name__}"
        return self.cache_format % {"scope": self.scope, "ident": ident}


def issue_tokens(user):
    access = jwt.encode(
        {"sub": user.email, "exp": datetime.now(timezone.utc) + timedelta(minutes=15)},
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    refresh = secrets.token_urlsafe(48)
    RefreshToken.objects.create(
        user=user,
        token_hash=hashlib.sha256(refresh.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}


def valid_refresh(raw):
    digest = hashlib.sha256(raw.encode()).hexdigest()
    return RefreshToken.objects.filter(token_hash=digest, revoked=False, expires_at__gt=datetime.now(timezone.utc)).first()


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        if User.objects.filter(email=email).exists():
            logger.info("registration_rejected", extra={"event": "registration_rejected", "status": "duplicate"})
            return Response({"detail": "Email is already registered"}, status=status.HTTP_400_BAD_REQUEST)
        password = serializer.validated_data["password"]
        user = User.objects.create(email=email, hashed_password=bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode())
        logger.info("registration_completed", extra={"event": "registration_completed", "status": "success"})
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        email = request.data.get("username", request.data.get("email", ""))
        password = request.data.get("password", "")
        if not isinstance(email, str) or not isinstance(password, str):
            return Response({"detail": "Incorrect email or password"}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = LoginSerializer(data={"email": email.strip()})
        if not serializer.is_valid():
            return Response({"detail": "Enter a valid email address"}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(email=serializer.validated_data["email"].lower()).first()
        if not user or not bcrypt.checkpw(password.encode()[:72], user.hashed_password.encode()):
            logger.info("login_rejected", extra={"event": "login_rejected", "status": "failure"})
            return Response({"detail": "Incorrect email or password"}, status=status.HTTP_401_UNAUTHORIZED)
        logger.info("login_completed", extra={"event": "login_completed", "status": "success"})
        return Response(issue_tokens(user))


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        email = request.data.get("email", "")
        if isinstance(email, str):
            user = User.objects.filter(email=email.strip().lower()).first()
            if user:
                raw_token = secrets.token_urlsafe(48)
                PasswordResetToken.objects.filter(user=user, used=False).update(used=True)
                PasswordResetToken.objects.create(
                    user=user,
                    token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                )
                send_mail(
                    "Reset your Supplement Restock Tracker password",
                    f"Use this link within one hour to choose a new password:\n"
                    f"{settings.FRONTEND_URL}/password-reset?token={raw_token}\n\n"
                    f"If the link does not work, enter this token on the password reset page: {raw_token}",
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
        return Response({"detail": "If an account exists for that email, password reset instructions have been sent."})


class PasswordResetView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_token = serializer.validated_data["token"]
        token = None
        digest = hashlib.sha256(raw_token.encode()).hexdigest()
        token = PasswordResetToken.objects.filter(
            token_hash=digest, used=False, expires_at__gt=datetime.now(timezone.utc)
        ).first()
        if token is None:
            return Response({"detail": "Invalid or expired password reset token"}, status=status.HTTP_400_BAD_REQUEST)
        token.used = True
        token.save(update_fields=["used"])
        token.user.hashed_password = bcrypt.hashpw(serializer.validated_data["password"].encode()[:72], bcrypt.gensalt()).decode()
        token.user.save(update_fields=["hashed_password"])
        RefreshToken.objects.filter(user=token.user, revoked=False).update(revoked=True)
        PasswordResetToken.objects.filter(user=token.user, used=False).update(used=True)
        return Response({"detail": "Password has been reset"})


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw = request.data.get("refresh_token", "")
        token = valid_refresh(raw) if isinstance(raw, str) else None
        if token is None:
            return Response({"detail": "Invalid or expired refresh token"}, status=status.HTTP_401_UNAUTHORIZED)
        token.revoked = True
        token.save(update_fields=["revoked"])
        return Response(issue_tokens(token.user))


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw = request.data.get("refresh_token", "")
        token = valid_refresh(raw) if isinstance(raw, str) else None
        if token:
            token.revoked = True
            token.save(update_fields=["revoked"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class NotificationSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        value = request.data.get("notifications_enabled")
        if not isinstance(value, bool):
            return Response({"detail": "notifications_enabled must be a boolean"}, status=status.HTTP_400_BAD_REQUEST)
        request.user.notifications_enabled = value
        request.user.save(update_fields=["notifications_enabled"])
        return Response(UserSerializer(request.user).data)


class NotificationsRunView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if not settings.NOTIFICATIONS_SECRET or request.headers.get("X-Notifications-Secret") != settings.NOTIFICATIONS_SECRET:
            return Response({"detail": "Invalid or missing notifications secret"}, status=status.HTTP_401_UNAUTHORIZED)
        emails_sent = run_low_stock_check(request_id=getattr(request, "request_id", None))
        return Response({"emails_sent": emails_sent})


class SupplementListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        supplements = Supplement.objects.filter(user=request.user).prefetch_related("sources")
        return Response(SupplementSerializer(supplements, many=True, context={"request": request}).data)

    def post(self, request):
        serializer = SupplementSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        supplement = serializer.save()
        return Response(SupplementSerializer(supplement, context={"request": request}).data, status=status.HTTP_201_CREATED)


def owned_supplement_or_404(supplement_id, user):
    try:
        return Supplement.objects.prefetch_related("sources").get(id=supplement_id, user=user)
    except Supplement.DoesNotExist:
        raise NotFound(f"Supplement {supplement_id} not found")


class SupplementDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, supplement_id):
        supplement = owned_supplement_or_404(supplement_id, request.user)
        return Response(SupplementSerializer(supplement, context={"request": request}).data)

    def put(self, request, supplement_id):
        return self._update(request, supplement_id)

    def patch(self, request, supplement_id):
        return self._update(request, supplement_id, partial=True)

    def _update(self, request, supplement_id, partial=False):
        supplement = owned_supplement_or_404(supplement_id, request.user)
        serializer = SupplementSerializer(supplement, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(SupplementSerializer(supplement, context={"request": request}).data)

    def delete(self, request, supplement_id):
        owned_supplement_or_404(supplement_id, request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RestockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, supplement_id):
        supplement = owned_supplement_or_404(supplement_id, request.user)
        raw_total = request.query_params.get("new_total_doses")
        if raw_total is not None:
            try:
                total = int(raw_total)
                if total <= 0: raise ValueError
            except ValueError:
                return Response({"detail": "new_total_doses must be greater than 0"}, status=status.HTTP_400_BAD_REQUEST)
            supplement.total_doses = total
        supplement.start_date = date.today()
        supplement.skipped_days_count = 0
        supplement.skipped_servings_count = 0
        supplement.extra_servings_count = 0
        supplement.save()
        return Response(SupplementSerializer(supplement, context={"request": request}).data)


class ServingAdjustmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, supplement_id):
        supplement = owned_supplement_or_404(supplement_id, request.user)
        serializer = ServingAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        adjustment = serializer.validated_data
        if adjustment["type"] == "skipped":
            supplement.skipped_servings_count += adjustment["amount"]
        else:
            supplement.extra_servings_count += adjustment["amount"]
        supplement.save(update_fields=["skipped_servings_count", "extra_servings_count"])
        return Response(SupplementSerializer(supplement, context={"request": request}).data)


class SourceListView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, supplement_id):
        try:
            supplement = Supplement.objects.get(id=supplement_id, user=request.user)
        except Supplement.DoesNotExist:
            raise NotFound(f"Supplement {supplement_id} not found")
        serializer = SourceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(supplement=supplement)
        return Response(SupplementSerializer(supplement, context={"request": request}).data, status=status.HTTP_201_CREATED)


class SourceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, source_id):
        source = Source.objects.filter(id=source_id, supplement__user=request.user).first()
        if source is None:
            raise NotFound(f"Source {source_id} not found")
        source.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
