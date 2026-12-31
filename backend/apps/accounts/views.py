"""REST API views for Knowvia authentication, password reset, Gmail sign-in, and users."""

from django.conf import settings
from django.contrib.auth import login, logout
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from .models import UserProfile
from .permissions import IsKnowviaAdmin
from apps.learning.models import Institute, SchoolClass, Subject
from .serializers import (
    ForgotPasswordSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    get_or_create_user_profile,
)
from .services import (
    find_user_by_identifier,
    is_google_oauth_configured,
    send_password_reset_for_identifier,
    verify_google_id_token,
)


class AuthConfigApiView(APIView):
    """Exposes public authentication configuration flags (e.g. Gmail OAuth readiness)."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """Return non-secret OAuth client IDs and enabled login methods for clients."""
        return Response(
            {
                "google_enabled": is_google_oauth_configured(),
                "google_web_client_id": getattr(settings, "GOOGLE_OAUTH_WEB_CLIENT_ID", "")
                or getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", ""),
                "google_android_client_id": getattr(settings, "GOOGLE_OAUTH_ANDROID_CLIENT_ID", "")
                or getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", ""),
                "supports_email_login": True,
                "supports_password_reset": True,
            },
            status=status.HTTP_200_OK,
        )


class ApiLoginView(APIView):
    """Authenticates a user (web or React Native app) via username or email + password."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Verify credentials, start a session, and return the user profile + DRF token."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        profile = get_or_create_user_profile(user)
        token, _ = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response(
            {
                "message": "Login successful.",
                "token": token.key,
                "user": UserProfileSerializer(profile).data,
            },
            status=status.HTTP_200_OK,
        )


class RegisterApiView(APIView):
    """Creates a new Knowvia Student, Teacher, or Parent account and returns an auth token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Validate sign-up details, persist the new user in PostgreSQL, and sign them in."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        profile = get_or_create_user_profile(user)
        token, _ = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response(
            {
                "message": "Welcome to Knowvia! Your account has been created.",
                "token": token.key,
                "user": UserProfileSerializer(profile).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ForgotPasswordApiView(APIView):
    """Triggers a Knowvia password reset link for a matching username or email address."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Validate the identifier and send a signed reset link via the configured email backend."""
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = send_password_reset_for_identifier(
            serializer.validated_data["identifier"], request=request
        )
        return Response(
            {
                "message": result["message"],
                "reset_url": result["debug_reset_url"],
            },
            status=status.HTTP_200_OK,
        )


class GoogleLoginApiView(APIView):
    """Authenticates an existing Knowvia user using a verified Google / Gmail ID token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Verify the Google ID token, link the user profile if needed, and issue a DRF token."""
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not is_google_oauth_configured():
            return Response(
                {
                    "detail": (
                        "Gmail / Google sign-in requires a Google OAuth Client ID in backend/.env "
                        "(GOOGLE_OAUTH_WEB_CLIENT_ID / GOOGLE_OAUTH_ANDROID_CLIENT_ID)."
                    ),
                    "configured": False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            claims = verify_google_id_token(serializer.validated_data["id_token"])
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        email = claims["email"]
        user = find_user_by_identifier(email)
        if user is None or not user.is_active:
            return Response(
                {"detail": f"No active Knowvia account is linked to {email}."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = get_or_create_user_profile(user)
        if not profile.is_google_linked:
            profile.is_google_linked = True
            profile.save(update_fields=["is_google_linked"])

        token, _ = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response(
            {
                "message": "Signed in with Google successfully.",
                "token": token.key,
                "user": UserProfileSerializer(profile).data,
            },
            status=status.HTTP_200_OK,
        )


class ApiLogoutView(APIView):
    """Deletes the active DRF token and ends the user's session."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Invalidate the caller's token and clear the Django session."""
        Token.objects.filter(user=request.user).delete()
        logout(request)
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """Returns the authenticated user's Knowvia profile details."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Fetch and serialize the currently signed-in user's profile."""
        profile = get_or_create_user_profile(request.user)
        return Response(UserProfileSerializer(profile).data, status=status.HTTP_200_OK)


class UserDirectoryView(APIView):
    """Lists Knowvia user profiles for admin dashboard management screens."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Return all users filtered optionally by role (admins only)."""
        caller_profile = get_or_create_user_profile(request.user)
        if not caller_profile.is_admin_role():
            return Response(
                {"detail": "Admin permissions are required to view the user directory."},
                status=status.HTTP_403_FORBIDDEN,
            )
        queryset = (
            UserProfile.objects.select_related("user", "institute", "school_class")
            .prefetch_related("assigned_subjects")
            .all()
        )
        role_filter = request.query_params.get("role")
        if role_filter:
            queryset = queryset.filter(role=role_filter)
        return Response(UserProfileSerializer(queryset, many=True).data, status=status.HTTP_200_OK)


class AdminManageUserListCreateView(APIView):
    """Admin API to list or create Students, Teachers, Parents, and Admin accounts."""

    permission_classes = [IsKnowviaAdmin]

    def get(self, request):
        """Return user profiles with optional role and search query filtering."""
        qs = (
            UserProfile.objects.select_related("user", "institute", "school_class")
            .prefetch_related("assigned_subjects")
            .all()
        )
        role_filter = request.query_params.get("role")
        if role_filter:
            qs = qs.filter(role=role_filter)
        search = request.query_params.get("search", "").strip().lower()
        if search:
            qs = [
                p for p in qs
                if search in p.user.username.lower()
                or search in (p.user.email or "").lower()
                or search in p.user.get_full_name().lower()
            ]
        return Response(UserProfileSerializer(qs, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        """Create a new Knowvia user account with role, institute, class, or assigned subjects."""
        username = (request.data.get("username") or "").strip()
        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or "Knowvia@2026"
        full_name = (request.data.get("full_name") or "").strip()
        role = request.data.get("role") or UserProfile.Role.STUDENT
        level = request.data.get("learning_level") or UserProfile.LearningLevel.INTERMEDIATE
        phone = (request.data.get("phone_number") or "").strip()

        if not username:
            return Response({"detail": "Username is required."}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username__iexact=username).exists():
            return Response({"detail": "Username already exists."}, status=status.HTTP_400_BAD_REQUEST)
        if email and User.objects.filter(email__iexact=email).exists():
            return Response({"detail": "Email already exists."}, status=status.HTTP_400_BAD_REQUEST)

        parts = full_name.split(None, 1)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=parts[0] if parts else "",
            last_name=parts[1] if len(parts) > 1 else "",
            is_staff=role in {UserProfile.Role.PLATFORM_ADMIN, UserProfile.Role.INSTITUTE_ADMIN},
        )
        profile = UserProfile.objects.create(
            user=user,
            role=role,
            learning_level=level,
            phone_number=phone,
            institute=Institute.objects.filter(pk=request.data.get("institute")).first(),
            school_class=SchoolClass.objects.filter(pk=request.data.get("school_class")).first(),
        )
        subject_ids = request.data.get("assigned_subject_ids")
        if isinstance(subject_ids, list):
            profile.assigned_subjects.set(Subject.objects.filter(pk__in=subject_ids))
        return Response(UserProfileSerializer(profile).data, status=status.HTTP_201_CREATED)


class AdminManageUserDetailView(APIView):
    """Admin API to edit, block/unblock, assign subjects/classes, or delete a user profile."""

    permission_classes = [IsKnowviaAdmin]

    def patch(self, request, profile_id: int):
        """Update user metadata, active/blocked status, role, class, or assigned subjects."""
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        user = profile.user

        if "full_name" in request.data:
            parts = (request.data.get("full_name") or "").strip().split(None, 1)
            user.first_name = parts[0] if parts else ""
            user.last_name = parts[1] if len(parts) > 1 else ""
        if "email" in request.data:
            user.email = (request.data.get("email") or "").strip().lower()
        if "is_active" in request.data:
            # Prevent an admin from accidentally locking themselves out.
            if user.pk == request.user.pk and not bool(request.data.get("is_active")):
                return Response(
                    {"detail": "You cannot block your own active admin account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.is_active = bool(request.data.get("is_active"))
        if request.data.get("password"):
            user.set_password(request.data["password"])

        if "role" in request.data:
            new_role = request.data["role"]
            if new_role in {c[0] for c in UserProfile.Role.choices}:
                profile.role = new_role
                user.is_staff = new_role in {UserProfile.Role.PLATFORM_ADMIN, UserProfile.Role.INSTITUTE_ADMIN} or user.is_superuser
        if "learning_level" in request.data:
            profile.learning_level = request.data["learning_level"]
        if "phone_number" in request.data:
            profile.phone_number = (request.data.get("phone_number") or "").strip()
        if "institute" in request.data:
            profile.institute = Institute.objects.filter(pk=request.data.get("institute")).first()
        if "school_class" in request.data:
            profile.school_class = SchoolClass.objects.filter(pk=request.data.get("school_class")).first()
        if "assigned_subject_ids" in request.data and isinstance(request.data["assigned_subject_ids"], list):
            profile.assigned_subjects.set(Subject.objects.filter(pk__in=request.data["assigned_subject_ids"]))

        user.save()
        profile.save()
        return Response(UserProfileSerializer(profile).data, status=status.HTTP_200_OK)

    def delete(self, request, profile_id: int):
        """Delete a user account from PostgreSQL (protects self-deletion)."""
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        if profile.user.pk == request.user.pk:
            return Response(
                {"detail": "You cannot delete your own active admin account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        profile.user.delete()
        return Response({"message": "User deleted."}, status=status.HTTP_200_OK)


class ProfileUpdateApiView(APIView):
    """Allows the currently signed-in user/admin to view and edit their own profile & password."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Return the signed-in user's full profile."""
        return Response(UserProfileSerializer(get_or_create_user_profile(request.user)).data)

    def patch(self, request):
        """Update name, email, phone number, learning level, and optionally password."""
        user = request.user
        profile = get_or_create_user_profile(user)

        if "full_name" in request.data:
            parts = (request.data.get("full_name") or "").strip().split(None, 1)
            user.first_name = parts[0] if parts else ""
            user.last_name = parts[1] if len(parts) > 1 else ""
        if "email" in request.data:
            new_email = (request.data.get("email") or "").strip().lower()
            if new_email and User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
                return Response({"detail": "That email is already in use."}, status=status.HTTP_400_BAD_REQUEST)
            user.email = new_email
        if "phone_number" in request.data:
            profile.phone_number = (request.data.get("phone_number") or "").strip()
        if "learning_level" in request.data:
            profile.learning_level = request.data["learning_level"]

        new_password = request.data.get("new_password") or ""
        if new_password:
            if len(new_password) < 6:
                return Response(
                    {"detail": "New password must be at least 6 characters."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.set_password(new_password)

        user.save()
        profile.save()
        return Response(
            {"message": "Profile updated successfully.", "user": UserProfileSerializer(profile).data},
            status=status.HTTP_200_OK,
        )
