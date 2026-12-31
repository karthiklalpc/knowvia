"""Core PostgreSQL models representing Knowvia's workflow and CBSE Class 10 Science scope."""

from django.contrib.auth.models import User
from django.db import models


class Institute(models.Model):
    """Represents a school or coaching institute configured by the Platform Admin."""

    name = models.CharField(max_length=160)
    code = models.CharField(max_length=32, unique=True)
    city = models.CharField(max_length=80, default="Kochi")
    board = models.CharField(max_length=40, default="CBSE")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        """Return institute name and unique code for readable listings."""
        return f"{self.name} ({self.code})"


class Subject(models.Model):
    """Academic subject inside a board and grade (initial scope: CBSE Class 10 Science)."""

    name = models.CharField(max_length=120)
    board = models.CharField(max_length=40, default="CBSE")
    grade_level = models.CharField(max_length=20, default="Class 10")
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["grade_level", "name"]
        unique_together = ("name", "board", "grade_level")

    def __str__(self) -> str:
        """Format the subject with its board and class level."""
        return f"{self.board} {self.grade_level} - {self.name}"


class Chapter(models.Model):
    """Syllabus chapter grouping curated notes, recorded classes, and student doubts."""

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="chapters")
    number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=180)
    summary = models.TextField(blank=True)
    is_core_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["subject", "number"]
        unique_together = ("subject", "number")

    def __str__(self) -> str:
        """Display the chapter number and title together."""
        return f"Ch. {self.number}: {self.title}"


class Topic(models.Model):
    """Specific syllabus topic with curated notes for the AI explanation engine."""

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="topics")
    title = models.CharField(max_length=180)
    curated_notes = models.TextField(blank=True)
    key_formula = models.CharField(max_length=160, blank=True)
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["chapter", "order"]

    def __str__(self) -> str:
        """Return the chapter reference and topic name."""
        return f"{self.chapter.title} - {self.title}"


class RecordedClass(models.Model):
    """Teacher-uploaded recorded video class reviewed and published by Institute Admins."""

    class Status(models.TextChoices):
        """Publication status workflow for recorded lessons."""

        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending Review"
        PUBLISHED = "published", "Published"
        HIDDEN = "hidden", "Hidden"

    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name="recorded_classes")
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="recorded_classes")
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="recorded_classes")
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="taught_classes")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    video_url = models.URLField(blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=25)
    checkpoint_count = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Recorded Classes"

    def __str__(self) -> str:
        """Return the recorded class title and its publication status."""
        return f"{self.title} [{self.get_status_display()}]"


class DoubtLog(models.Model):
    """Records a student doubt submitted via text, voice, photo, or YouTube companion."""

    class InputMode(models.TextChoices):
        """Supported doubt input modes from the Knowvia student workflow."""

        TEXT = "text", "Text"
        VOICE = "voice", "Voice"
        PHOTO = "photo", "Photo / OCR"
        YOUTUBE = "youtube", "YouTube Extension"

    class Level(models.TextChoices):
        """Adaptive explanation level applied to the AI tutor response."""

        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced / Pro"

    student = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="doubts")
    chapter = models.ForeignKey(Chapter, on_delete=models.SET_NULL, null=True, blank=True, related_name="doubts")
    question_text = models.TextField()
    input_mode = models.CharField(max_length=20, choices=InputMode.choices, default=InputMode.TEXT)
    explanation_level = models.CharField(max_length=20, choices=Level.choices, default=Level.INTERMEDIATE)
    ai_summary = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        """Return a short preview of the student's question."""
        preview = self.question_text[:50]
        return f"{preview}..." if len(self.question_text) > 50 else preview


class PlatformSetting(models.Model):
    """Key-value configuration table managed by Platform Admins."""

    key = models.CharField(max_length=80, unique=True)
    value = models.CharField(max_length=255)
    description = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["key"]

    def __str__(self) -> str:
        """Display the setting key and its active value."""
        return f"{self.key} = {self.value}"


class SchoolClass(models.Model):
    """Academic classroom/batch grouping students, subjects, and a class teacher."""

    name = models.CharField(max_length=120)
    grade_level = models.CharField(max_length=30, default="Class 10")
    section = models.CharField(max_length=20, blank=True, default="A")
    institute = models.ForeignKey(
        Institute,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="school_classes",
    )
    class_teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_school_classes",
    )
    subjects = models.ManyToManyField(
        Subject,
        blank=True,
        related_name="school_classes",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["grade_level", "name", "section"]
        verbose_name = "Class"
        verbose_name_plural = "Classes"

    def __str__(self) -> str:
        """Display grade, name, and section clearly in admin tables."""
        return f"{self.name} ({self.grade_level} {self.section})".strip()


class StudentProgress(models.Model):
    """Tracks each student's completion, quiz score, and activity per syllabus chapter."""

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="chapter_progress",
    )
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name="student_progress",
    )
    completion_percent = models.PositiveSmallIntegerField(default=0)
    videos_watched = models.PositiveSmallIntegerField(default=0)
    doubts_asked = models.PositiveSmallIntegerField(default=0)
    quiz_score = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        unique_together = ("student", "chapter")
        verbose_name = "Student Progress"
        verbose_name_plural = "Student Progress Records"

    def __str__(self) -> str:
        """Return student username, chapter, and completion percentage."""
        return f"{self.student.username} - Ch.{self.chapter.number} ({self.completion_percent}%)"
