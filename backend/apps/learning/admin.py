"""Django admin registrations for Knowvia learning models."""

from django.contrib import admin
from .models import (
    Chapter,
    DoubtLog,
    Institute,
    PlatformSetting,
    RecordedClass,
    SchoolClass,
    StudentProgress,
    Subject,
    Topic,
)


@admin.register(Institute)
class InstituteAdmin(admin.ModelAdmin):
    """Configures Institute listings in Django Admin."""

    list_display = ("name", "code", "board", "city", "is_active", "created_at")
    list_filter = ("board", "is_active")
    search_fields = ("name", "code", "city")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    """Configures Subject listings in Django Admin."""

    list_display = ("name", "board", "grade_level", "created_at")
    list_filter = ("board", "grade_level")


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    """Configures Chapter listings in Django Admin."""

    list_display = ("number", "title", "subject", "is_core_demo")
    list_filter = ("subject", "is_core_demo")
    search_fields = ("title", "summary")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    """Configures Topic listings in Django Admin."""

    list_display = ("title", "chapter", "key_formula", "order")
    list_filter = ("chapter",)


@admin.register(RecordedClass)
class RecordedClassAdmin(admin.ModelAdmin):
    """Configures RecordedClass listings in Django Admin."""

    list_display = ("title", "institute", "chapter", "teacher", "status", "duration_minutes", "checkpoint_count")
    list_filter = ("status", "institute", "chapter")
    search_fields = ("title", "description")


@admin.register(DoubtLog)
class DoubtLogAdmin(admin.ModelAdmin):
    """Configures DoubtLog listings in Django Admin."""

    list_display = ("question_text", "student", "chapter", "input_mode", "explanation_level", "is_resolved", "created_at")
    list_filter = ("input_mode", "explanation_level", "is_resolved")
    search_fields = ("question_text", "ai_summary")


@admin.register(PlatformSetting)
class PlatformSettingAdmin(admin.ModelAdmin):
    """Configures PlatformSetting listings in Django Admin."""

    list_display = ("key", "value", "description", "updated_at")
    search_fields = ("key", "value")


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    """Configures academic class listings in Django Admin."""

    list_display = ("name", "grade_level", "section", "institute", "class_teacher", "is_active")
    list_filter = ("grade_level", "institute", "is_active")
    search_fields = ("name", "section")


@admin.register(StudentProgress)
class StudentProgressAdmin(admin.ModelAdmin):
    """Configures StudentProgress tracking records in Django Admin."""

    list_display = ("student", "chapter", "completion_percent", "videos_watched", "doubts_asked", "quiz_score", "updated_at")
    list_filter = ("chapter",)
    search_fields = ("student__username", "chapter__title")
