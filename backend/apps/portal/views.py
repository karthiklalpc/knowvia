"""Django views powering the Knowvia Home page, Unified Sign-In/Join, Member Hub, and Admin Dashboard."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from apps.accounts.models import UserProfile
from apps.accounts.serializers import get_or_create_user_profile
from apps.accounts.services import (
    authenticate_with_username_or_email,
    find_user_by_identifier,
    is_google_oauth_configured,
    send_password_reset_for_identifier,
    verify_google_id_token,
)
from apps.learning.models import Chapter, DoubtLog, Institute, PlatformSetting, RecordedClass
from .forms import (
    AdminLoginForm,
    ForgotPasswordForm,
    InstituteForm,
    JoinKnowviaForm,
    QuickDoubtForm,
    RecordedClassQuickForm,
    ResetPasswordConfirmForm,
)
from .services import get_dashboard_summary, get_home_context


def _redirect_for_role(profile: UserProfile):
    """Send Admins to Admin Dashboard, Teachers to Teacher Dashboard, and others to Student Portal."""
    if profile.is_admin_role():
        return redirect("portal:admin-dashboard")
    if profile.is_teacher_role():
        return redirect("portal:teacher-dashboard")
    return redirect("portal:member-dashboard")


def home_view(request):
    """Render the public Knowvia landing page populated with live PostgreSQL metrics."""
    context = get_home_context()
    return render(request, "portal/home.html", context)


def admin_login_view(request):
    """Handle unified Knowvia Sign-In for everyone (Students, Teachers, Parents, and Admins)."""
    if request.user.is_authenticated:
        profile = get_or_create_user_profile(request.user)
        return _redirect_for_role(profile)

    form = AdminLoginForm(request.POST or None)
    error_message = None

    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["username"].strip()
        password = form.cleaned_data["password"]
        user = authenticate_with_username_or_email(identifier, password)

        if user is None:
            error_message = "Invalid username/email or password. Please try again."
        else:
            profile = get_or_create_user_profile(user)
            login(request, user)
            next_url = request.GET.get("next")
            if next_url:
                return redirect(next_url)
            return _redirect_for_role(profile)

    google_web_client_id = (
        getattr(settings, "GOOGLE_OAUTH_WEB_CLIENT_ID", "")
        or getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
    )
    return render(
        request,
        "portal/admin_login.html",
        {
            "form": form,
            "error_message": error_message,
            "google_enabled": is_google_oauth_configured(),
            "google_web_client_id": google_web_client_id,
        },
    )


def join_knowvia_view(request):
    """Allow any Student, Teacher, or Parent to register a new Knowvia account."""
    if request.user.is_authenticated:
        return _redirect_for_role(get_or_create_user_profile(request.user))

    form = JoinKnowviaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        full_name = form.cleaned_data.get("full_name", "").strip()
        parts = full_name.split(None, 1)
        first_name = parts[0] if parts else ""
        last_name = parts[1] if len(parts) > 1 else ""

        user = User.objects.create_user(
            username=form.cleaned_data["username"].strip(),
            email=form.cleaned_data["email"].strip().lower(),
            password=form.cleaned_data["password"],
            first_name=first_name,
            last_name=last_name,
        )
        profile = UserProfile.objects.create(
            user=user,
            role=form.cleaned_data["role"],
            learning_level=form.cleaned_data["learning_level"],
        )
        login(request, user)
        messages.success(request, f"Welcome to Knowvia, {user.username}! Your account is ready.")
        return _redirect_for_role(profile)

    return render(request, "portal/join.html", {"form": form})


@login_required
def member_dashboard_view(request):
    """Render the Learning Hub accessible to every signed-in Knowvia member."""
    profile = get_or_create_user_profile(request.user)
    chapters = Chapter.objects.select_related("subject").prefetch_related("topics").all()
    published_classes = RecordedClass.objects.select_related(
        "institute", "chapter", "teacher"
    ).filter(status=RecordedClass.Status.PUBLISHED)
    my_doubts = DoubtLog.objects.select_related("chapter").filter(student=request.user)
    from apps.accounts.models import StudentRemark

    teacher_remarks = StudentRemark.objects.select_related("teacher").filter(student=profile)

    doubt_form = QuickDoubtForm(
        initial={"explanation_level": profile.learning_level}
    )

    return render(
        request,
        "portal/member_dashboard.html",
        {
            "profile": profile,
            "chapters": chapters,
            "published_classes": published_classes,
            "my_doubts": my_doubts,
            "teacher_remarks": teacher_remarks,
            "doubt_form": doubt_form,
            "stats": {
                "chapters": chapters.count(),
                "classes": published_classes.count(),
                "my_doubts": my_doubts.count(),
                "remarks": teacher_remarks.count(),
            },
        },
    )


@login_required
def ask_doubt_view(request):
    """Save a question submitted by any logged-in Knowvia member into PostgreSQL."""
    if request.method == "POST":
        form = QuickDoubtForm(request.POST)
        if form.is_valid():
            doubt = form.save(commit=False)
            doubt.student = request.user
            doubt.ai_summary = (
                "Saved to your Knowvia learning record. Step-by-step AI tutor explanation queued."
            )
            doubt.is_resolved = False
            doubt.save()
            messages.success(request, "Your doubt has been saved to Knowvia!")
        else:
            messages.error(request, "Please enter your question before submitting.")
    return redirect("portal:member-dashboard")


def google_login_web_view(request):
    """Verify a Google Identity Services ID token submitted from the web login page."""
    if request.method != "POST":
        return redirect("portal:admin-login")

    if not is_google_oauth_configured():
        messages.error(
            request,
            "Gmail / Google sign-in requires GOOGLE_OAUTH_WEB_CLIENT_ID in backend/.env.",
        )
        return redirect("portal:admin-login")

    id_token = request.POST.get("credential", "").strip()
    if not id_token:
        messages.error(request, "No Google credential token was received.")
        return redirect("portal:admin-login")

    try:
        claims = verify_google_id_token(id_token)
    except (ValueError, RuntimeError) as exc:
        messages.error(request, str(exc))
        return redirect("portal:admin-login")

    user = find_user_by_identifier(claims["email"])
    if user is None or not user.is_active:
        messages.error(request, f"No active Knowvia account is linked to {claims['email']}.")
        return redirect("portal:admin-login")

    profile = get_or_create_user_profile(user)
    if not profile.is_google_linked:
        profile.is_google_linked = True
        profile.save(update_fields=["is_google_linked"])

    login(request, user)
    messages.success(request, f"Signed in with Google as {user.username}.")
    return _redirect_for_role(profile)


def forgot_password_view(request):
    """Accept a username or email and send a signed Knowvia password reset link."""
    form = ForgotPasswordForm(request.POST or None)
    submitted = False
    feedback_message = None
    debug_reset_url = None

    if request.method == "POST" and form.is_valid():
        result = send_password_reset_for_identifier(
            form.cleaned_data["identifier"], request=request
        )
        submitted = True
        feedback_message = result["message"]
        debug_reset_url = result["debug_reset_url"]

    return render(
        request,
        "portal/forgot_password.html",
        {
            "form": form,
            "submitted": submitted,
            "feedback_message": feedback_message,
            "debug_reset_url": debug_reset_url,
        },
    )


def reset_password_confirm_view(request, uidb64: str, token: str):
    """Validate a signed reset token and let the user choose a new PostgreSQL password."""
    user = None
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    valid_link = user is not None and default_token_generator.check_token(user, token)
    form = ResetPasswordConfirmForm(request.POST or None)
    reset_done = False

    if valid_link and request.method == "POST" and form.is_valid():
        user.set_password(form.cleaned_data["new_password"])
        user.save(update_fields=["password"])
        reset_done = True
        messages.success(request, "Your password has been updated. You can sign in now.")

    return render(
        request,
        "portal/reset_password.html",
        {
            "form": form,
            "valid_link": valid_link,
            "reset_done": reset_done,
            "target_user": user,
        },
    )


def admin_logout_view(request):
    """Log out the current Knowvia session and return to the home page."""
    logout(request)
    messages.success(request, "You have been signed out of Knowvia.")
    return redirect("portal:home")


@login_required
def admin_dashboard_view(request):
    """Render the protected Knowvia Admin Dashboard (restricted to admin roles)."""
    profile = get_or_create_user_profile(request.user)
    if not profile.is_admin_role():
        messages.info(request, "Redirected to your Knowvia Learning Portal.")
        return redirect("portal:member-dashboard")

    summary = get_dashboard_summary()
    db_vendor = connection.vendor
    db_name = connection.settings_dict.get("NAME", "knowvia_db")
    db_port = connection.settings_dict.get("PORT", "5433")

    context = {
        **summary,
        "admin_profile": profile,
        "institute_form": InstituteForm(),
        "class_form": RecordedClassQuickForm(),
        "db_info": {
            "engine": "PostgreSQL" if "postgres" in db_vendor else db_vendor.title(),
            "name": db_name,
            "port": db_port,
        },
        "active_tab": request.GET.get("tab", "overview"),
    }
    return render(request, "portal/admin_dashboard.html", context)


@login_required
def add_institute_view(request):
    """Create a new institute record from the Admin Dashboard and persist it in PostgreSQL."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST" and profile.is_admin_role():
        form = InstituteForm(request.POST)
        if form.is_valid():
            institute = form.save()
            messages.success(request, f"Institute '{institute.name}' added successfully.")
        else:
            messages.error(request, "Could not add institute. Check that the code is unique.")
    return redirect("/admin-portal/dashboard/?tab=institutes")


@login_required
def toggle_institute_view(request, institute_id: int):
    """Activate or deactivate an institute from the Admin Dashboard."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST" and profile.is_admin_role():
        institute = get_object_or_404(Institute, pk=institute_id)
        institute.is_active = not institute.is_active
        institute.save(update_fields=["is_active"])
        state = "activated" if institute.is_active else "paused"
        messages.success(request, f"Institute '{institute.name}' {state}.")
    return redirect("/admin-portal/dashboard/?tab=institutes")


@login_required
def add_recorded_class_view(request):
    """Save or update a recorded video lesson from the Admin Dashboard."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST" and profile.is_admin_role():
        video_id = request.POST.get("video_id", "").strip()
        if video_id:
            instance = get_object_or_404(RecordedClass, pk=video_id)
            form = RecordedClassQuickForm(request.POST, instance=instance)
        else:
            form = RecordedClassQuickForm(request.POST)
        if form.is_valid():
            recorded_class = form.save(commit=False)
            if not video_id:
                recorded_class.teacher = request.user
            recorded_class.save()
            messages.success(request, f"Video lesson '{recorded_class.title}' saved.")
        else:
            messages.error(request, "Could not save video lesson. Please verify all fields.")
    next_tab = request.POST.get("next_tab", "videos")
    return redirect(f"/admin-portal/dashboard/?tab={next_tab}")


@login_required
def update_class_status_view(request, class_id: int):
    """Publish, hide, or mark a recorded class as pending from the Admin Dashboard."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST" and profile.is_admin_role():
        recorded_class = get_object_or_404(RecordedClass, pk=class_id)
        new_status = request.POST.get("status", "")
        valid_statuses = {choice[0] for choice in RecordedClass.Status.choices}
        if new_status in valid_statuses:
            recorded_class.status = new_status
            recorded_class.save(update_fields=["status"])
            messages.success(request, f"Updated '{recorded_class.title}' to {recorded_class.get_status_display()}.")
    next_tab = request.POST.get("next_tab", "publishing")
    return redirect(f"/admin-portal/dashboard/?tab={next_tab}")


@login_required
def update_setting_view(request, setting_id: int):
    """Update a global PlatformSetting value stored in PostgreSQL."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST" and profile.is_admin_role():
        setting = get_object_or_404(PlatformSetting, pk=setting_id)
        new_value = request.POST.get("value", "").strip()
        if new_value:
            setting.value = new_value
            setting.save(update_fields=["value"])
            messages.success(request, f"Setting '{setting.key}' updated.")
    return redirect("/admin-portal/dashboard/?tab=profile")
