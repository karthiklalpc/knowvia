"""DRF serializers for Knowvia learning entities and dashboard summary APIs."""

from rest_framework import serializers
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


class InstituteSerializer(serializers.ModelSerializer):
    """Serializes Institute records along with their recorded class count."""

    class_count = serializers.IntegerField(source="recorded_classes.count", read_only=True)

    class Meta:
        model = Institute
        fields = ["id", "name", "code", "city", "board", "is_active", "class_count", "created_at"]


class TopicSerializer(serializers.ModelSerializer):
    """Serializes syllabus Topic records with curated notes and formulas."""

    class Meta:
        model = Topic
        fields = ["id", "chapter", "title", "curated_notes", "key_formula", "order"]


class ChapterSerializer(serializers.ModelSerializer):
    """Serializes syllabus Chapter records with nested topic summaries."""

    subject_name = serializers.CharField(source="subject.name", read_only=True)
    topic_count = serializers.IntegerField(source="topics.count", read_only=True)
    topics = TopicSerializer(many=True, read_only=True)

    class Meta:
        model = Chapter
        fields = ["id", "subject", "subject_name", "number", "title", "summary", "is_core_demo", "topic_count", "topics"]


class SubjectSerializer(serializers.ModelSerializer):
    """Serializes Subject records with total chapter counts."""

    chapter_count = serializers.IntegerField(source="chapters.count", read_only=True)

    class Meta:
        model = Subject
        fields = ["id", "name", "board", "grade_level", "description", "chapter_count", "created_at"]


class RecordedClassSerializer(serializers.ModelSerializer):
    """Serializes RecordedClass records with readable chapter, institute, and status labels."""

    institute_name = serializers.CharField(source="institute.name", read_only=True)
    chapter_title = serializers.CharField(source="chapter.title", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = RecordedClass
        fields = [
            "id",
            "institute",
            "institute_name",
            "chapter",
            "chapter_title",
            "topic",
            "teacher",
            "teacher_name",
            "title",
            "description",
            "video_url",
            "duration_minutes",
            "checkpoint_count",
            "status",
            "status_label",
            "created_at",
        ]

    def get_teacher_name(self, obj: RecordedClass) -> str:
        """Return the assigned teacher's display name or 'Unassigned'."""
        if not obj.teacher:
            return "Unassigned"
        return obj.teacher.get_full_name().strip() or obj.teacher.username


class DoubtLogSerializer(serializers.ModelSerializer):
    """Serializes student DoubtLog entries for the dashboard and tutor history API."""

    student_name = serializers.SerializerMethodField()
    chapter_title = serializers.CharField(source="chapter.title", read_only=True, default="General Science")
    input_mode_label = serializers.CharField(source="get_input_mode_display", read_only=True)
    level_label = serializers.CharField(source="get_explanation_level_display", read_only=True)

    class Meta:
        model = DoubtLog
        fields = [
            "id",
            "student",
            "student_name",
            "chapter",
            "chapter_title",
            "question_text",
            "input_mode",
            "input_mode_label",
            "explanation_level",
            "level_label",
            "ai_summary",
            "is_resolved",
            "created_at",
        ]

    def get_student_name(self, obj: DoubtLog) -> str:
        """Return the student's display name or 'Anonymous Student'."""
        if not obj.student:
            return "Anonymous Student"
        return obj.student.get_full_name().strip() or obj.student.username


class PlatformSettingSerializer(serializers.ModelSerializer):
    """Serializes global PlatformSetting key-value entries."""

    class Meta:
        model = PlatformSetting
        fields = ["id", "key", "value", "description", "updated_at"]


class SchoolClassSerializer(serializers.ModelSerializer):
    """Serializes academic classrooms/batches with teacher, subjects, and student counts."""

    institute_name = serializers.CharField(source="institute.name", read_only=True, default=None)
    teacher_name = serializers.SerializerMethodField()
    subject_names = serializers.SerializerMethodField()
    student_count = serializers.IntegerField(source="enrolled_students.count", read_only=True)

    class Meta:
        model = SchoolClass
        fields = [
            "id",
            "name",
            "grade_level",
            "section",
            "institute",
            "institute_name",
            "class_teacher",
            "teacher_name",
            "subjects",
            "subject_names",
            "student_count",
            "is_active",
            "created_at",
        ]

    def get_teacher_name(self, obj: SchoolClass) -> str:
        """Return the assigned class teacher's display name or 'Unassigned'."""
        if not obj.class_teacher:
            return "Unassigned"
        return obj.class_teacher.get_full_name().strip() or obj.class_teacher.username

    def get_subject_names(self, obj: SchoolClass) -> list[str]:
        """Return readable names of subjects attached to this class."""
        return [str(s) for s in obj.subjects.all()]


class StudentProgressSerializer(serializers.ModelSerializer):
    """Serializes per-chapter student progress metrics for admin monitoring."""

    student_username = serializers.CharField(source="student.username", read_only=True)
    student_name = serializers.SerializerMethodField()
    chapter_title = serializers.CharField(source="chapter.title", read_only=True)
    chapter_number = serializers.IntegerField(source="chapter.number", read_only=True)

    class Meta:
        model = StudentProgress
        fields = [
            "id",
            "student",
            "student_username",
            "student_name",
            "chapter",
            "chapter_number",
            "chapter_title",
            "completion_percent",
            "videos_watched",
            "doubts_asked",
            "quiz_score",
            "updated_at",
        ]

    def get_student_name(self, obj: StudentProgress) -> str:
        """Return the student's full name, falling back to their username."""
        return obj.student.get_full_name().strip() or obj.student.username
