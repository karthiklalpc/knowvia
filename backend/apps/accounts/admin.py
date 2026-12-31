"""Django admin registrations for Knowvia user profiles and Teacher Module tables."""

from django.contrib import admin
from .models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Configures how Knowvia UserProfile records appear in Django Admin."""

    list_display = ("user", "role", "institute", "school_class", "learning_level", "is_google_linked", "created_at")
    list_filter = ("role", "learning_level", "institute", "is_google_linked")
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name")


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    """Configures TeacherProfile listings in Django Admin."""

    list_display = ("teacher_id", "full_name", "user", "mobile", "qualification", "specialization", "experience_years", "created_at")
    search_fields = ("full_name", "user__username", "qualification", "specialization", "mobile")


@admin.register(TeacherClassAssignment)
class TeacherClassAssignmentAdmin(admin.ModelAdmin):
    """Configures TeacherClassAssignment records in Django Admin."""

    list_display = ("assignment_id", "teacher", "school_class", "subject", "assigned_date")
    list_filter = ("school_class", "subject")
    search_fields = ("teacher__full_name", "school_class__name", "subject__name")


@admin.register(StudentRemark)
class StudentRemarkAdmin(admin.ModelAdmin):
    """Configures StudentRemark feedback records in Django Admin."""

    list_display = ("remark_id", "teacher", "student", "remark_text", "created_at")
    list_filter = ("teacher",)
    search_fields = ("teacher__full_name", "student__user__username", "remark_text")