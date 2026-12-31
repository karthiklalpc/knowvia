"""PostgreSQL models matching Knowvia's 2. Student Module database design schema."""

from django.contrib.auth.models import User
from django.db import models


class LanguageChoice(models.TextChoices):
    """Supported student interaction languages (defaults to Malayalam)."""

    MALAYALAM = "malayalam", "Malayalam"
    ENGLISH = "english", "English"


class StudentProfile(models.Model):
    """Stores extended learner details matching the STUDENT PROFILE schema table."""

    class Gender(models.TextChoices):
        """Gender options for a student profile."""

        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    student_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    full_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=12, choices=Gender.choices, blank=True)
    school_class = models.ForeignKey(
        "learning.SchoolClass",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profiles",
        db_column="class_id",
    )
    school_name = models.CharField(max_length=150, blank=True)
    preferred_language = models.CharField(
        max_length=20,
        choices=LanguageChoice.choices,
        default=LanguageChoice.MALAYALAM,
    )
    profile_photo = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name", "student_id"]
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"

    def __str__(self) -> str:
        """Return student's full name and preferred language."""
        return f"{self.full_name} ({self.get_preferred_language_display()})"


class StudentSubject(models.Model):
    """Tracks subjects selected by a student (STUDENT SUBJECTS table)."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="selected_subjects")
    subject = models.ForeignKey("learning.Subject", on_delete=models.CASCADE, related_name="student_selections")
    selected_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-selected_date"]
        unique_together = ("student", "subject")
        verbose_name = "Student Subject"
        verbose_name_plural = "Student Subjects"

    def __str__(self) -> str:
        """Format student name with selected subject."""
        return f"{self.student.full_name} -> {self.subject.name}"


class StudentQuestion(models.Model):
    """Stores student doubts asked via text, voice, or image (STUDENT QUESTIONS table)."""

    class QuestionType(models.TextChoices):
        """Supported doubt input types."""

        TEXT = "text", "Text"
        VOICE = "voice", "Voice"
        IMAGE = "image", "Image"

    question_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="questions")
    subject = models.ForeignKey(
        "learning.Subject",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_questions",
    )
    chapter = models.ForeignKey(
        "learning.Chapter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_questions",
    )
    question_type = models.CharField(max_length=12, choices=QuestionType.choices, default=QuestionType.TEXT)
    question_text = models.TextField()
    voice_file = models.CharField(max_length=255, blank=True)
    image_file = models.CharField(max_length=255, blank=True)
    language = models.CharField(max_length=20, choices=LanguageChoice.choices, default=LanguageChoice.MALAYALAM)
    asked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-asked_at"]
        verbose_name = "Student Question"
        verbose_name_plural = "Student Questions"

    def __str__(self) -> str:
        """Return short preview of the student's question."""
        preview = self.question_text[:48]
        return f"{preview}..." if len(self.question_text) > 48 else preview


class AIResponse(models.Model):
    """Stores AI tutor explanations generated for a StudentQuestion (AI RESPONSES table)."""

    response_id = models.AutoField(primary_key=True)
    question = models.ForeignKey(StudentQuestion, on_delete=models.CASCADE, related_name="ai_responses")
    character_name = models.CharField(max_length=80, default="Knowvia AI Tutor")
    answer_text = models.TextField()
    voice_file = models.CharField(max_length=255, blank=True)
    media_url = models.CharField(max_length=255, blank=True)
    language = models.CharField(max_length=20, choices=LanguageChoice.choices, default=LanguageChoice.MALAYALAM)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "AI Response"
        verbose_name_plural = "AI Responses"

    def __str__(self) -> str:
        """Identify the AI response linked to its question."""
        return f"Response #{self.response_id} for Q#{self.question_id}"


class ChapterProgress(models.Model):
    """Tracks per-chapter completion status and timestamps (CHAPTER PROGRESS table)."""

    class Status(models.TextChoices):
        """Chapter learning lifecycle statuses."""

        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"

    progress_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="chapter_progress_items")
    chapter = models.ForeignKey("learning.Chapter", on_delete=models.CASCADE, related_name="learner_progress_items")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    completion_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    last_accessed = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_accessed"]
        unique_together = ("student", "chapter")
        verbose_name = "Chapter Progress"
        verbose_name_plural = "Chapter Progress Records"

    def __str__(self) -> str:
        """Display student, chapter, status, and percentage."""
        return f"{self.student.full_name} - Ch.{self.chapter.number} ({self.completion_percent}%)"


class Quiz(models.Model):
    """Practice quiz linked to a syllabus chapter."""

    quiz_id = models.AutoField(primary_key=True)
    chapter = models.ForeignKey("learning.Chapter", on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    total_marks = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["chapter__number", "quiz_id"]
        verbose_name_plural = "Quizzes"

    def __str__(self) -> str:
        """Return quiz title with chapter number."""
        return f"Ch.{self.chapter.number} - {self.title}"


class QuizQuestion(models.Model):
    """Multiple-choice question belonging to a Quiz."""

    OPTION_CHOICES = [("A", "A"), ("B", "B"), ("C", "C"), ("D", "D")]

    question_id = models.AutoField(primary_key=True)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    option_a = models.CharField(max_length=220)
    option_b = models.CharField(max_length=220)
    option_c = models.CharField(max_length=220)
    option_d = models.CharField(max_length=220)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    explanation = models.TextField(blank=True)

    class Meta:
        ordering = ["question_id"]

    def __str__(self) -> str:
        """Return short preview of the MCQ text."""
        return self.question_text[:60]


class QuizAttempt(models.Model):
    """Records a completed student quiz attempt (QUIZ ATTEMPTS table)."""

    attempt_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="quiz_attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    score = models.IntegerField(default=0)
    total_marks = models.IntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    time_taken_sec = models.IntegerField(default=0)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-attempted_at"]
        verbose_name = "Quiz Attempt"
        verbose_name_plural = "Quiz Attempts"

    def __str__(self) -> str:
        """Summarize attempt score and percentage."""
        return f"{self.student.full_name} - {self.quiz.title} ({self.percentage}%)"


class QuizAttemptAnswer(models.Model):
    """Stores each selected MCQ option inside a QuizAttempt (QUIZ ATTEMPT ANSWERS table)."""

    answer_id = models.AutoField(primary_key=True)
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name="attempt_answers")
    selected_option = models.CharField(max_length=1)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["answer_id"]
        verbose_name = "Quiz Attempt Answer"
        verbose_name_plural = "Quiz Attempt Answers"

    def __str__(self) -> str:
        """Return option and correctness indicator."""
        flag = "Correct" if self.is_correct else "Wrong"
        return f"Q#{self.question_id}: {self.selected_option} ({flag})"


class LearningHistory(models.Model):
    """Logs every student study action across platforms (LEARNING HISTORY table)."""

    class ActivityType(models.TextChoices):
        """Supported activity categories matching the schema enum."""

        QUESTION = "question", "Question Asked"
        VIDEO = "video", "Video Watched"
        VOICE = "voice", "Voice Doubt"
        QUIZ = "quiz", "Quiz Completed"
        CHAPTER_VIEW = "chapter_view", "Chapter Viewed"

    history_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="learning_history")
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices)
    reference_id = models.IntegerField(null=True, blank=True)
    activity_detail = models.CharField(max_length=255)
    duration_sec = models.IntegerField(default=0)
    activity_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-activity_time"]
        verbose_name = "Learning History"
        verbose_name_plural = "Learning History Records"

    def __str__(self) -> str:
        """Return activity type and short description."""
        return f"{self.student.full_name}: {self.get_activity_type_display()} - {self.activity_detail[:40]}"
