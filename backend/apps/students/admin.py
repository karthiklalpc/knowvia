"""Django admin registrations for all Knowvia Student Module tables."""

from django.contrib import admin
from .models import (
    AIResponse,
    ChapterProgress,
    LearningHistory,
    Quiz,
    QuizAttempt,
    QuizAttemptAnswer,
    QuizQuestion,
    StudentProfile,
    StudentQuestion,
    StudentSubject,
)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    """Configures StudentProfile listings in Django Admin."""

    list_display = ("student_id", "full_name", "user", "school_class", "school_name", "preferred_language", "created_at")
    list_filter = ("preferred_language", "gender", "school_class")
    search_fields = ("full_name", "user__username", "school_name")


@admin.register(StudentSubject)
class StudentSubjectAdmin(admin.ModelAdmin):
    """Configures StudentSubject selections."""

    list_display = ("id", "student", "subject", "selected_date")


@admin.register(StudentQuestion)
class StudentQuestionAdmin(admin.ModelAdmin):
    """Configures StudentQuestion entries."""

    list_display = ("question_id", "student", "subject", "chapter", "question_type", "language", "asked_at")
    list_filter = ("question_type", "language")


@admin.register(AIResponse)
class AIResponseAdmin(admin.ModelAdmin):
    """Configures AIResponse entries."""

    list_display = ("response_id", "question", "character_name", "language", "created_at")


@admin.register(ChapterProgress)
class ChapterProgressAdmin(admin.ModelAdmin):
    """Configures ChapterProgress tracking."""

    list_display = ("progress_id", "student", "chapter", "status", "completion_percent", "last_accessed", "completed_at")
    list_filter = ("status", "chapter")


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Configures Quiz listings."""

    list_display = ("quiz_id", "title", "chapter", "total_marks", "created_at")


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    """Configures MCQ QuizQuestion items."""

    list_display = ("question_id", "quiz", "correct_option", "question_text")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    """Configures QuizAttempt records."""

    list_display = ("attempt_id", "student", "quiz", "score", "total_marks", "percentage", "time_taken_sec", "attempted_at")


@admin.register(QuizAttemptAnswer)
class QuizAttemptAnswerAdmin(admin.ModelAdmin):
    """Configures QuizAttemptAnswer rows."""

    list_display = ("answer_id", "attempt", "question", "selected_option", "is_correct")


@admin.register(LearningHistory)
class LearningHistoryAdmin(admin.ModelAdmin):
    """Configures LearningHistory activity logs."""

    list_display = ("history_id", "student", "activity_type", "activity_detail", "duration_sec", "activity_time")
    list_filter = ("activity_type",)
