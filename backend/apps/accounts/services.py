"""Shared authentication helpers for Knowvia Web Portal and REST API clients."""

import json
import urllib.error
import urllib.parse
import urllib.request
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Q
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def find_user_by_identifier(identifier: str) -> User | None:
    """Locate an active Django user matching either a username or an email address."""
    cleaned = (identifier or "").strip()
    if not cleaned:
        return None
    return (
        User.objects.filter(Q(username__iexact=cleaned) | Q(email__iexact=cleaned))
        .order_by("id")
        .first()
    )


def authenticate_with_username_or_email(identifier: str, password: str) -> User | None:
    """Authenticate a user using either their username or their registered email address."""
    cleaned = (identifier or "").strip()
    if not cleaned or not password:
        return None

    # First attempt standard Django username authentication.
    user = authenticate(username=cleaned, password=password)
    if user is not None:
        return user

    # If the user entered an email (or mixed-case username), resolve and verify the password.
    candidate = find_user_by_identifier(cleaned)
    if candidate is None:
        return None
    return authenticate(username=candidate.username, password=password)


def build_password_reset_link(user: User, request=None) -> str:
    """Generate a signed, single-use Knowvia password reset URL for the given user."""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    path = reverse("portal:reset-password-confirm", kwargs={"uidb64": uidb64, "token": token})
    if request is not None:
        return request.build_absolute_uri(path)
    return f"http://127.0.0.1:8000{path}"


def send_password_reset_for_identifier(identifier: str, request=None) -> dict:
    """Send a password reset link if the account exists and return safe response metadata."""
    user = find_user_by_identifier(identifier)
    generic_message = (
        "If an account matches that username or email, a password reset link has been sent."
    )
    if user is None or not user.is_active:
        return {"sent": False, "message": generic_message, "debug_reset_url": None}

    reset_url = build_password_reset_link(user, request=request)
    recipient = user.email or f"{user.username}@knowvia.local"

    send_mail(
        subject="Knowvia — Password Reset Request",
        message=(
            f"Hello {user.get_full_name().strip() or user.username},\n\n"
            f"Use the link below to reset your Knowvia password:\n{reset_url}\n\n"
            "If you did not request this, you can safely ignore this email."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient],
        fail_silently=True,
    )

    return {
        "sent": True,
        "message": generic_message,
        # Only expose the direct reset link locally while DEBUG is True (no real SMTP needed in dev).
        "debug_reset_url": reset_url if settings.DEBUG else None,
    }


def get_configured_google_client_ids() -> list[str]:
    """Return all non-empty Google OAuth Client IDs configured in backend/.env."""
    candidates = [
        getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", ""),
        getattr(settings, "GOOGLE_OAUTH_WEB_CLIENT_ID", ""),
        getattr(settings, "GOOGLE_OAUTH_ANDROID_CLIENT_ID", ""),
    ]
    return [cid.strip() for cid in candidates if cid and cid.strip()]


def is_google_oauth_configured() -> bool:
    """Check whether at least one Google OAuth Client ID is configured for Gmail login."""
    return len(get_configured_google_client_ids()) > 0


def verify_google_id_token(id_token: str) -> dict:
    """Verify a Google ID token against Google's tokeninfo endpoint and return its claims."""
    allowed_client_ids = get_configured_google_client_ids()
    if not allowed_client_ids:
        raise RuntimeError(
            "Google/Gmail sign-in is not configured yet. Add GOOGLE_OAUTH_WEB_CLIENT_ID "
            "(and optionally GOOGLE_OAUTH_ANDROID_CLIENT_ID) to backend/.env."
        )

    query = urllib.parse.urlencode({"id_token": id_token})
    url = f"https://oauth2.googleapis.com/tokeninfo?{query}"
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            claims = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ValueError("Invalid or expired Google sign-in token.") from exc
    except Exception as exc:
        raise RuntimeError("Could not reach Google to verify your sign-in token.") from exc

    if claims.get("aud") not in allowed_client_ids:
        raise ValueError("Google token audience does not match this Knowvia application.")
    if str(claims.get("email_verified", "")).lower() != "true":
        raise ValueError("Your Google email address must be verified before signing in.")
    if not claims.get("email"):
        raise ValueError("Google did not return an email address for this account.")
    return claims
