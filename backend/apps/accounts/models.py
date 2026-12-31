"""Database models for Knowvia user roles, profiles, subject assignments, and class links."""

from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    """Stores Knowvia-specific role, institute, class, subject assignments, and learning level."""

    class Role(models.TextChoices):
        """Supported platform roles based on the Knowvia workflow specification."""

        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"
        INSTITUTE_ADMIN = "institute_admin", "Institute Admin"
        PLATFORM_ADMIN = "platform_admin", "Platform Admin"
        PARENT = "parent", "Parent (Optional)"

    class LearningLevel(models.TextChoices):
        """Working adaptive explanation levels for AI Tutor explanations."""

        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced / Pro"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="knowvia_profile",
    )
    role = models.CharField(
        max_length=24,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    institute = models.ForeignKey(
        "learning.Institute",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
    )
    school_class = models.ForeignKey(
        "learning.SchoolClass",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enrolled_students",
    )
    assigned_subjects = models.ManyToManyField(
        "learning.Subject",
        blank=True,
        related_name="assigned_teachers",
    )
    learning_level = models.CharField(
        max_length=20,
        choices=LearningLevel.choices,
        default=LearningLevel.INTERMEDIATE,
    )
    phone_number = models.CharField(max_length=20, blank=True)
    is_google_linked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__username"]
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self) -> str:
        """Return a readable username and role label for admin listings."""
        return f"{self.user.username} ({self.get_role_display()})"

    def is_admin_role(self) -> bool:
        """Check whether this user can access the Knowvia Admin Dashboard."""
        return self.role in {self.Role.PLATFORM_ADMIN, self.Role.INSTITUTE_ADMIN} or self.user.is_staff

    def is_teacher_role(self) -> bool:
        """Check whether this user holds the Teacher role."""
        return self.role == self.Role.TEACHER


class TeacherProfile(models.Model):
    """Stores extended teacher profile attributes matching Knowvia's Teacher Module schema."""

    teacher_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
    )
    full_name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15, blank=True)
    qualification = models.CharField(max_length=100, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    profile_photo = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name", "teacher_id"]
        verbose_name = "Teacher Profile"
        verbose_name_plural = "Teacher Profiles"

    def __str__(self) -> str:
        """Return teacher's full name and specialization for readable admin listings."""
        spec = f" - {self.specialization}" if self.specialization else ""
        return f"{self.full_name}{spec}"


class TeacherClassAssignment(models.Model):
    """Maps a TeacherProfile to a specific academic Class and Subject."""

    assignment_id = models.AutoField(primary_key=True)
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        related_name="class_assignments",
    )
    school_class = models.ForeignKey(
        "learning.SchoolClass",
        on_delete=models.CASCADE,
        related_name="teacher_assignments",
        db_column="class_id",
    )
    subject = models.ForeignKey(
        "learning.Subject",
        on_delete=models.CASCADE,
        related_name="teacher_assignments",
        db_column="subject_id",
    )
    assigned_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assigned_date"]
        unique_together = ("teacher", "school_class", "subject")
        verbose_name = "Teacher Class Assignment"
        verbose_name_plural = "Teacher Class Assignments"

    def __str__(self) -> str:
        """Return teacher, class, and subject assignment label."""
        return f"{self.teacher.full_name} -> {self.school_class.name} ({self.subject.name})"


class StudentRemark(models.Model):
    """Stores qualitative feedback remarks written by a Teacher about a Student."""

    remark_id = models.AutoField(primary_key=True)
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        related_name="given_remarks",
    )
    student = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="teacher_remarks",
    )
    remark_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Student Remark"
        verbose_name_plural = "Student Remarks"

    def __str__(self) -> str:
        """Return a short summary of the remark linking teacher and student."""
        return f"Remark by {self.teacher.full_name} for {self.student.user.username}"
