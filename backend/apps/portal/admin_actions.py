"""POST action handlers powering all 12 Knowvia Admin Dashboard management modules."""

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect
from apps.accounts.models import UserProfile
from apps.accounts.serializers import get_or_create_user_profile
from apps.learning.models import (
    Chapter,
    Institute,
    RecordedClass,
    SchoolClass,
    StudentProgress,
    Subject,
    Topic,
)
from apps.learning.views import build_csv_report_response


def _require_admin(request) -> bool:
    """Verify the caller holds an active admin role and flash an error if not."""
    profile = get_or_create_user_profile(request.user)
    if not profile.is_admin_role():
        messages.error(request, "Admin permissions are required for this action.")
        return False
    return True


def _split_name(full_name: str) -> tuple[str, str]:
    """Split a full name string into (first_name, last_name)."""
    parts = (full_name or "").strip().split(None, 1)
    return (parts[0], parts[1] if len(parts) > 1 else "") if parts else ("", "")


# ---------------------------------------------------------------------------
# Student & Teacher Management (Add, Edit, Block/Unblock, Delete, Assign)
# ---------------------------------------------------------------------------

@login_required
def admin_save_member_view(request, target_role: str):
    """Create or update a Student or Teacher account from the Admin Dashboard."""
    tab = "students" if target_role == UserProfile.Role.STUDENT else "teachers"
    if request.method != "POST" or not _require_admin(request):
        return redirect(f"/admin-portal/dashboard/?tab={tab}")

    profile_id = request.POST.get("profile_id", "").strip()
    username = request.POST.get("username", "").strip()
    email = request.POST.get("email", "").strip().lower()
    full_name = request.POST.get("full_name", "").strip()
    phone = request.POST.get("phone_number", "").strip()
    password = request.POST.get("password", "").strip()
    level = request.POST.get("learning_level", UserProfile.LearningLevel.INTERMEDIATE)
    institute = Institute.objects.filter(pk=request.POST.get("institute") or None).first()
    school_class = SchoolClass.objects.filter(pk=request.POST.get("school_class") or None).first()
    first_name, last_name = _split_name(full_name)

    if profile_id:
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        user = profile.user
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        if password:
            user.set_password(password)
        user.save()
        profile.phone_number = phone
        profile.learning_level = level
        profile.institute = institute
        profile.school_class = school_class
        profile.save()
        if target_role == UserProfile.Role.TEACHER:
            subject_ids = request.POST.getlist("assigned_subjects")
            profile.assigned_subjects.set(Subject.objects.filter(pk__in=subject_ids))
        messages.success(request, f"Updated '{user.username}' successfully.")
    else:
        if not username:
            messages.error(request, "Username is required.")
            return redirect(f"/admin-portal/dashboard/?tab={tab}")
        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, f"Username '{username}' already exists.")
            return redirect(f"/admin-portal/dashboard/?tab={tab}")
        if email and User.objects.filter(email__iexact=email).exists():
            messages.error(request, f"Email '{email}' is already registered.")
            return redirect(f"/admin-portal/dashboard/?tab={tab}")
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password or "Knowvia@2026",
            first_name=first_name,
            last_name=last_name,
        )
        profile = UserProfile.objects.create(
            user=user,
            role=target_role,
            phone_number=phone,
            learning_level=level,
            institute=institute,
            school_class=school_class,
        )
        if target_role == UserProfile.Role.TEACHER:
            subject_ids = request.POST.getlist("assigned_subjects")
            profile.assigned_subjects.set(Subject.objects.filter(pk__in=subject_ids))
        messages.success(request, f"Added {profile.get_role_display()} '{user.username}'.")

    return redirect(f"/admin-portal/dashboard/?tab={tab}")


@login_required
def admin_toggle_user_block_view(request, profile_id: int):
    """Block or unblock any user account from the Admin Dashboard."""
    tab = request.POST.get("next_tab", "users")
    if request.method == "POST" and _require_admin(request):
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        if profile.user.pk == request.user.pk:
            messages.error(request, "You cannot block your own active admin account.")
        else:
            profile.user.is_active = not profile.user.is_active
            profile.user.save(update_fields=["is_active"])
            state = "unblocked" if profile.user.is_active else "blocked"
            messages.success(request, f"User '{profile.user.username}' {state}.")
    return redirect(f"/admin-portal/dashboard/?tab={tab}")


@login_required
def admin_delete_user_view(request, profile_id: int):
    """Delete a user record from PostgreSQL while protecting self-deletion."""
    tab = request.POST.get("next_tab", "users")
    if request.method == "POST" and _require_admin(request):
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        if profile.user.pk == request.user.pk:
            messages.error(request, "You cannot delete your own active admin account.")
        else:
            name = profile.user.username
            profile.user.delete()
            messages.success(request, f"Deleted user '{name}'.")
    return redirect(f"/admin-portal/dashboard/?tab={tab}")


@login_required
def admin_update_user_role_view(request, profile_id: int):
    """Change a user's Knowvia role from the Users & Roles management table."""
    if request.method == "POST" and _require_admin(request):
        profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=profile_id)
        new_role = request.POST.get("role", "")
        valid_roles = {c[0] for c in UserProfile.Role.choices}
        if new_role in valid_roles:
            profile.role = new_role
            profile.save(update_fields=["role"])
            profile.user.is_staff = (
                new_role in {UserProfile.Role.PLATFORM_ADMIN, UserProfile.Role.INSTITUTE_ADMIN}
                or profile.user.is_superuser
            )
            profile.user.save(update_fields=["is_staff"])
            messages.success(request, f"Updated role for '{profile.user.username}' to {profile.get_role_display()}.")
    return redirect("/admin-portal/dashboard/?tab=users")


# ---------------------------------------------------------------------------
# Class Management (Academic batches / classrooms)
# ---------------------------------------------------------------------------

@login_required
def admin_save_school_class_view(request):
    """Create or update an academic class/batch with teacher and assigned subjects."""
    if request.method == "POST" and _require_admin(request):
        class_id = request.POST.get("class_id", "").strip()
        name = request.POST.get("name", "").strip()
        grade_level = request.POST.get("grade_level", "Class 10").strip()
        section = request.POST.get("section", "A").strip()
        institute = Institute.objects.filter(pk=request.POST.get("institute") or None).first()
        teacher = User.objects.filter(pk=request.POST.get("class_teacher") or None).first()
        subject_ids = request.POST.getlist("subjects")

        if not name:
            messages.error(request, "Class name is required.")
            return redirect("/admin-portal/dashboard/?tab=classes")

        if class_id:
            sc = get_object_or_404(SchoolClass, pk=class_id)
            sc.name = name
            sc.grade_level = grade_level
            sc.section = section
            sc.institute = institute
            sc.class_teacher = teacher
            sc.save()
            sc.subjects.set(Subject.objects.filter(pk__in=subject_ids))
            messages.success(request, f"Updated class '{sc.name}'.")
        else:
            sc = SchoolClass.objects.create(
                name=name,
                grade_level=grade_level,
                section=section,
                institute=institute,
                class_teacher=teacher,
            )
            sc.subjects.set(Subject.objects.filter(pk__in=subject_ids))
            messages.success(request, f"Created class '{sc.name}'.")
    return redirect("/admin-portal/dashboard/?tab=classes")


@login_required
def admin_delete_school_class_view(request, class_id: int):
    """Delete an academic class/batch from PostgreSQL."""
    if request.method == "POST" and _require_admin(request):
        sc = get_object_or_404(SchoolClass, pk=class_id)
        name = sc.name
        sc.delete()
        messages.success(request, f"Deleted class '{name}'.")
    return redirect("/admin-portal/dashboard/?tab=classes")


# ---------------------------------------------------------------------------
# Subject, Chapter, & Topic Management
# ---------------------------------------------------------------------------

@login_required
def admin_save_subject_view(request):
    """Create or edit an academic subject."""
    if request.method == "POST" and _require_admin(request):
        subject_id = request.POST.get("subject_id", "").strip()
        name = request.POST.get("name", "").strip()
        board = request.POST.get("board", "CBSE").strip()
        grade_level = request.POST.get("grade_level", "Class 10").strip()
        description = request.POST.get("description", "").strip()

        if not name:
            messages.error(request, "Subject name is required.")
            return redirect("/admin-portal/dashboard/?tab=subjects")

        if subject_id:
            subj = get_object_or_404(Subject, pk=subject_id)
            subj.name = name
            subj.board = board
            subj.grade_level = grade_level
            subj.description = description
            subj.save()
            messages.success(request, f"Updated subject '{subj.name}'.")
        else:
            Subject.objects.create(name=name, board=board, grade_level=grade_level, description=description)
            messages.success(request, f"Added subject '{name}'.")
    return redirect("/admin-portal/dashboard/?tab=subjects")


@login_required
def admin_delete_subject_view(request, subject_id: int):
    """Delete an academic subject and cascade-clean its chapters."""
    if request.method == "POST" and _require_admin(request):
        subj = get_object_or_404(Subject, pk=subject_id)
        name = subj.name
        subj.delete()
        messages.success(request, f"Deleted subject '{name}'.")
    return redirect("/admin-portal/dashboard/?tab=subjects")


@login_required
def admin_save_chapter_view(request):
    """Create or edit a syllabus chapter."""
    if request.method == "POST" and _require_admin(request):
        chapter_id = request.POST.get("chapter_id", "").strip()
        subject = Subject.objects.filter(pk=request.POST.get("subject") or None).first()
        number = request.POST.get("number", "").strip()
        title = request.POST.get("title", "").strip()
        summary = request.POST.get("summary", "").strip()
        is_core_demo = request.POST.get("is_core_demo") == "on"

        if not subject or not title or not number.isdigit():
            messages.error(request, "Subject, chapter number, and title are required.")
            return redirect("/admin-portal/dashboard/?tab=chapters")

        if chapter_id:
            ch = get_object_or_404(Chapter, pk=chapter_id)
            ch.subject = subject
            ch.number = int(number)
            ch.title = title
            ch.summary = summary
            ch.is_core_demo = is_core_demo
            ch.save()
            messages.success(request, f"Updated chapter '{ch.title}'.")
        else:
            Chapter.objects.create(
                subject=subject,
                number=int(number),
                title=title,
                summary=summary,
                is_core_demo=is_core_demo,
            )
            messages.success(request, f"Created chapter '{title}'.")
    return redirect("/admin-portal/dashboard/?tab=chapters")


@login_required
def admin_delete_chapter_view(request, chapter_id: int):
    """Delete a syllabus chapter from PostgreSQL."""
    if request.method == "POST" and _require_admin(request):
        ch = get_object_or_404(Chapter, pk=chapter_id)
        title = ch.title
        ch.delete()
        messages.success(request, f"Deleted chapter '{title}'.")
    return redirect("/admin-portal/dashboard/?tab=chapters")


@login_required
def admin_save_topic_view(request):
    """Create or edit a curated topic inside a chapter."""
    if request.method == "POST" and _require_admin(request):
        topic_id = request.POST.get("topic_id", "").strip()
        chapter = Chapter.objects.filter(pk=request.POST.get("chapter") or None).first()
        title = request.POST.get("title", "").strip()
        key_formula = request.POST.get("key_formula", "").strip()
        curated_notes = request.POST.get("curated_notes", "").strip()
        order_raw = request.POST.get("order", "1").strip()
        order = int(order_raw) if order_raw.isdigit() else 1

        if not chapter or not title:
            messages.error(request, "Chapter and topic title are required.")
            return redirect("/admin-portal/dashboard/?tab=chapters")

        if topic_id:
            topic = get_object_or_404(Topic, pk=topic_id)
            topic.chapter = chapter
            topic.title = title
            topic.key_formula = key_formula
            topic.curated_notes = curated_notes
            topic.order = order
            topic.save()
            messages.success(request, f"Updated topic '{topic.title}'.")
        else:
            Topic.objects.create(
                chapter=chapter,
                title=title,
                key_formula=key_formula,
                curated_notes=curated_notes,
                order=order,
            )
            messages.success(request, f"Added topic '{title}'.")
    return redirect("/admin-portal/dashboard/?tab=chapters")


@login_required
def admin_delete_topic_view(request, topic_id: int):
    """Delete a topic inside a chapter."""
    if request.method == "POST" and _require_admin(request):
        topic = get_object_or_404(Topic, pk=topic_id)
        title = topic.title
        topic.delete()
        messages.success(request, f"Deleted topic '{title}'.")
    return redirect("/admin-portal/dashboard/?tab=chapters")


# ---------------------------------------------------------------------------
# Video Management & Progress Tracking & Reports & Admin Profile
# ---------------------------------------------------------------------------

@login_required
def admin_delete_video_view(request, class_id: int):
    """Delete a recorded video lesson from PostgreSQL."""
    if request.method == "POST" and _require_admin(request):
        cls = get_object_or_404(RecordedClass, pk=class_id)
        title = cls.title
        cls.delete()
        messages.success(request, f"Deleted video '{title}'.")
    return redirect("/admin-portal/dashboard/?tab=videos")


@login_required
def admin_save_progress_view(request):
    """Create or update a student's chapter progress record."""
    if request.method == "POST" and _require_admin(request):
        student = User.objects.filter(pk=request.POST.get("student") or None).first()
        chapter = Chapter.objects.filter(pk=request.POST.get("chapter") or None).first()
        if not student or not chapter:
            messages.error(request, "Student and chapter are required.")
            return redirect("/admin-portal/dashboard/?tab=progress")

        def _num(field: str, max_val: int = 100) -> int:
            raw = request.POST.get(field, "0").strip()
            val = int(raw) if raw.isdigit() else 0
            return max(0, min(max_val, val))

        StudentProgress.objects.update_or_create(
            student=student,
            chapter=chapter,
            defaults={
                "completion_percent": _num("completion_percent", 100),
                "videos_watched": _num("videos_watched", 500),
                "doubts_asked": _num("doubts_asked", 500),
                "quiz_score": _num("quiz_score", 100),
            },
        )
        messages.success(request, f"Saved progress for '{student.username}' in Ch. {chapter.number}.")
    return redirect("/admin-portal/dashboard/?tab=progress")


@login_required
def admin_export_report_view(request, report_type: str):
    """Download a live PostgreSQL CSV report for users, doubts, classes, or progress."""
    if not _require_admin(request):
        return redirect("portal:admin-dashboard")
    if report_type not in {"users", "doubts", "classes", "progress"}:
        messages.error(request, "Unknown report type requested.")
        return redirect("/admin-portal/dashboard/?tab=reports")
    return build_csv_report_response(report_type)


@login_required
def admin_update_profile_view(request):
    """Update the signed-in admin's profile info and optional new password."""
    if request.method == "POST" and _require_admin(request):
        user = request.user
        profile = get_or_create_user_profile(user)
        first_name, last_name = _split_name(request.POST.get("full_name", ""))
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone_number", "").strip()
        new_password = request.POST.get("new_password", "").strip()

        if email and User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            messages.error(request, "That email is already used by another account.")
            return redirect("/admin-portal/dashboard/?tab=profile")

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        if new_password:
            if len(new_password) < 6:
                messages.error(request, "New password must be at least 6 characters.")
                return redirect("/admin-portal/dashboard/?tab=profile")
            user.set_password(new_password)
        user.save()
        if new_password:
            update_session_auth_hash(request, user)

        profile.phone_number = phone
        profile.save(update_fields=["phone_number"])
        messages.success(request, "Your profile has been updated.")
    return redirect("/admin-portal/dashboard/?tab=profile")
