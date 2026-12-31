"""Web views for Knowvia's Teacher Module: dashboard, profile, class assignments, and student remarks."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from apps.accounts.models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile
from apps.accounts.serializers import get_or_create_teacher_profile, get_or_create_user_profile
from apps.learning.models import Chapter, DoubtLog, Institute, RecordedClass, SchoolClass, StudentProgress, Subject


def _require_teacher_or_admin(request) -> bool:
    """Confirm the caller is authenticated as a Teacher or Admin."""
    profile = get_or_create_user_profile(request.user)
    if not (profile.is_teacher_role() or profile.is_admin_role()):
        messages.error(request, "Teacher permissions are required to access this workspace.")
        return False
    return True


@login_required
def teacher_dashboard_view(request):
    """Render the dedicated Knowvia Teacher Dashboard styled in Dark Teal Glassmorphism."""
    if not _require_teacher_or_admin(request):
        return redirect("portal:member-dashboard")

    user_profile = get_or_create_user_profile(request.user)
    teacher_profile = get_or_create_teacher_profile(request.user)
    assignments = (
        TeacherClassAssignment.objects.select_related("school_class", "subject")
        .filter(teacher=teacher_profile)
    )
    remarks = (
        StudentRemark.objects.select_related("student__user")
        .filter(teacher=teacher_profile)
    )
    my_videos = RecordedClass.objects.select_related("chapter", "institute").filter(teacher=request.user)
    students = UserProfile.objects.select_related("user", "school_class").filter(role=UserProfile.Role.STUDENT)
    progress_records = StudentProgress.objects.select_related("student", "chapter").all()
    recent_doubts = DoubtLog.objects.select_related("student", "chapter").all()[:12]

    return render(
        request,
        "portal/teacher_dashboard.html",
        {
            "user_profile": user_profile,
            "teacher_profile": teacher_profile,
            "assignments": assignments,
            "remarks": remarks,
            "my_videos": my_videos,
            "students": students,
            "progress_records": progress_records,
            "recent_doubts": recent_doubts,
            "chapters": Chapter.objects.select_related("subject").all(),
            "institutes": Institute.objects.all(),
            "kpis": {
                "assigned_classes": assignments.values("school_class_id").distinct().count(),
                "assigned_subjects": assignments.values("subject_id").distinct().count(),
                "videos_uploaded": my_videos.count(),
                "published_videos": my_videos.filter(status=RecordedClass.Status.PUBLISHED).count(),
                "remarks_written": remarks.count(),
                "total_students": students.count(),
            },
            "db_info": {
                "engine": "PostgreSQL" if "postgres" in connection.vendor else connection.vendor.title(),
                "name": connection.settings_dict.get("NAME", "knowvia_db"),
                "port": connection.settings_dict.get("PORT", "5433"),
            },
            "active_tab": request.GET.get("tab", "overview"),
        },
    )


@login_required
def teacher_update_profile_view(request):
    """Save updates to the signed-in teacher's TeacherProfile table record."""
    if request.method == "POST" and _require_teacher_or_admin(request):
        tp = get_or_create_teacher_profile(request.user)
        tp.full_name = request.POST.get("full_name", tp.full_name).strip() or tp.full_name
        tp.mobile = request.POST.get("mobile", "").strip()
        tp.qualification = request.POST.get("qualification", "").strip()
        tp.specialization = request.POST.get("specialization", "").strip()
        exp_raw = request.POST.get("experience_years", "0").strip()
        tp.experience_years = int(exp_raw) if exp_raw.isdigit() else 0
        tp.profile_photo = request.POST.get("profile_photo", "").strip()
        tp.save()

        parts = tp.full_name.split(None, 1)
        request.user.first_name = parts[0] if parts else ""
        request.user.last_name = parts[1] if len(parts) > 1 else ""
        request.user.save(update_fields=["first_name", "last_name"])

        up = get_or_create_user_profile(request.user)
        up.phone_number = tp.mobile
        up.save(update_fields=["phone_number"])
        messages.success(request, "Teacher profile updated successfully.")
    return redirect("/teacher/?tab=profile")


@login_required
def teacher_save_remark_view(request):
    """Create or update a StudentRemark authored by the signed-in teacher."""
    if request.method == "POST" and _require_teacher_or_admin(request):
        tp = get_or_create_teacher_profile(request.user)
        remark_id = request.POST.get("remark_id", "").strip()
        student_profile = UserProfile.objects.filter(pk=request.POST.get("student_id") or None).first()
        remark_text = request.POST.get("remark_text", "").strip()

        if not remark_text:
            messages.error(request, "Please write a remark before saving.")
            return redirect("/teacher/?tab=remarks")

        if remark_id:
            remark = get_object_or_404(StudentRemark, pk=remark_id, teacher=tp)
            remark.remark_text = remark_text
            if student_profile:
                remark.student = student_profile
            remark.save()
            messages.success(request, "Student remark updated.")
        elif student_profile:
            StudentRemark.objects.create(teacher=tp, student=student_profile, remark_text=remark_text)
            messages.success(request, f"Remark saved for {student_profile.user.username}.")
        else:
            messages.error(request, "Please select a student.")
    return redirect("/teacher/?tab=remarks")


@login_required
def teacher_delete_remark_view(request, remark_id: int):
    """Delete a StudentRemark owned by the signed-in teacher (or any remark for admins)."""
    if request.method == "POST" and _require_teacher_or_admin(request):
        up = get_or_create_user_profile(request.user)
        if up.is_admin_role():
            remark = get_object_or_404(StudentRemark, pk=remark_id)
        else:
            tp = get_or_create_teacher_profile(request.user)
            remark = get_object_or_404(StudentRemark, pk=remark_id, teacher=tp)
        remark.delete()
        messages.success(request, "Remark deleted.")
    next_url = request.POST.get("next_url", "/teacher/?tab=remarks")
    return redirect(next_url)


@login_required
def teacher_upload_video_view(request):
    """Submit a new recorded video lesson owned by the signed-in teacher for review."""
    if request.method == "POST" and _require_teacher_or_admin(request):
        title = request.POST.get("title", "").strip()
        chapter = Chapter.objects.filter(pk=request.POST.get("chapter") or None).first()
        institute = (
            Institute.objects.filter(pk=request.POST.get("institute") or None).first()
            or Institute.objects.first()
        )
        dur_raw = request.POST.get("duration_minutes", "25").strip()
        cp_raw = request.POST.get("checkpoint_count", "0").strip()

        if not title or not chapter or not institute:
            messages.error(request, "Title, chapter, and institute are required.")
            return redirect("/teacher/?tab=videos")

        RecordedClass.objects.create(
            institute=institute,
            chapter=chapter,
            teacher=request.user,
            title=title,
            description=request.POST.get("description", "").strip(),
            video_url=request.POST.get("video_url", "").strip(),
            duration_minutes=int(dur_raw) if dur_raw.isdigit() else 25,
            checkpoint_count=int(cp_raw) if cp_raw.isdigit() else 0,
            status=RecordedClass.Status.PENDING,
        )
        messages.success(request, f"Video '{title}' submitted for publishing review.")
    return redirect("/teacher/?tab=videos")


@login_required
def admin_assign_teacher_class_view(request):
    """Admin action assigning a Class + Subject pair to a TeacherProfile."""
    up = get_or_create_user_profile(request.user)
    if request.method == "POST" and up.is_admin_role():
        teacher_user_profile = UserProfile.objects.filter(pk=request.POST.get("teacher_profile_id") or None).first()
        school_class = SchoolClass.objects.filter(pk=request.POST.get("school_class") or None).first()
        subject = Subject.objects.filter(pk=request.POST.get("subject") or None).first()
        if teacher_user_profile and school_class and subject:
            tp = get_or_create_teacher_profile(teacher_user_profile.user)
            TeacherClassAssignment.objects.get_or_create(
                teacher=tp,
                school_class=school_class,
                subject=subject,
            )
            teacher_user_profile.assigned_subjects.add(subject)
            messages.success(request, f"Assigned {tp.full_name} to {school_class.name} ({subject.name}).")
        else:
            messages.error(request, "Select a teacher, class, and subject.")
    return redirect("/admin-portal/dashboard/?tab=teachers")


@login_required
def admin_delete_teacher_assignment_view(request, assignment_id: int):
    """Admin action removing a TeacherClassAssignment row."""
    up = get_or_create_user_profile(request.user)
    if request.method == "POST" and up.is_admin_role():
        assignment = get_object_or_404(TeacherClassAssignment, pk=assignment_id)
        assignment.delete()
        messages.success(request, "Class assignment removed.")
    return redirect("/admin-portal/dashboard/?tab=teachers")
