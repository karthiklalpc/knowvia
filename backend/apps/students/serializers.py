"""DRF serializers for all Knowvia 2. Student Module tables."""

from rest_framework import serializers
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


class StudentProfileSerializer(serializers.ModelSerializer):
    """Serializes STUDENT PROFILE fields plus readable class and language labels."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    class_name = serializers.CharField(source="school_class.name", read_only=True, default=None)
    language_label = serializers.CharField(source="get_preferred_language_display", read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            "student_id",
            "user",
            "username",
            "email",
            "full_name",
            "date_of_birth",
            "gender",
            "school_class",
            "class_name",
            "school_name",
            "preferred_language",
            "language_label",
            "profile_photo",
            "created_at",
        ]
        read_only_fields = ["student_id", "user", "created_at"]


class StudentSubjectSerializer(serializers.ModelSerializer):
    """Serializes STUDENT SUBJECTS rows."""

    subject_name = serializers.CharField(source="subject.name", read_only=True)
    board = serializers.CharField(source="subject.board", read_only=True)
    grade_level = serializers.CharField(source="subject.grade_level", read_only=True)

    class Meta:
        model = StudentSubject
        fields = ["id", "student", "subject", "subject_name", "board", "grade_level", "selected_date"]


class AIResponseSerializer(serializers.ModelSerializer):
    """Serializes AI RESPONSES linked to a student's question."""

    class Meta:
        model = AIResponse
        fields = ["response_id", "question", "character_name", "answer_text", "voice_file", "media_url", "language", "created_at"]


class StudentQuestionSerializer(serializers.ModelSerializer):
    """Serializes STUDENT QUESTIONS together with generated AI tutor responses."""

    subject_name = serializers.CharField(source="subject.name", read_only=True, default=None)
    chapter_title = serializers.CharField(source="chapter.title", read_only=True, default=None)
    ai_responses = AIResponseSerializer(many=True, read_only=True)

    class Meta:
        model = StudentQuestion
        fields = [
            "question_id",
            "student",
            "subject",
            "subject_name",
            "chapter",
            "chapter_title",
            "question_type",
            "question_text",
            "voice_file",
            "image_file",
            "language",
            "asked_at",
            "ai_responses",
        ]


class ChapterProgressSerializer(serializers.ModelSerializer):
    """Serializes CHAPTER PROGRESS rows."""

    chapter_number = serializers.IntegerField(source="chapter.number", read_only=True)
    chapter_title = serializers.CharField(source="chapter.title", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = ChapterProgress
        fields = [
            "progress_id",
            "student",
            "chapter",
            "chapter_number",
            "chapter_title",
            "status",
            "status_label",
            "completion_percent",
            "last_accessed",
            "completed_at",
        ]


class QuizQuestionPublicSerializer(serializers.ModelSerializer):
    """Serializes quiz MCQ questions without exposing the answer key before submission."""

    class Meta:
        model = QuizQuestion
        fields = ["question_id", "question_text", "option_a", "option_b", "option_c", "option_d"]


class QuizSerializer(serializers.ModelSerializer):
    """Serializes a practice Quiz together with its MCQ questions."""

    chapter_number = serializers.IntegerField(source="chapter.number", read_only=True)
    chapter_title = serializers.CharField(source="chapter.title", read_only=True)
    questions = QuizQuestionPublicSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ["quiz_id", "chapter", "chapter_number", "chapter_title", "title", "description", "total_marks", "questions"]


class QuizAttemptAnswerSerializer(serializers.ModelSerializer):
    """Serializes graded answers inside a completed QuizAttempt."""

    question_text = serializers.CharField(source="question.question_text", read_only=True)
    correct_option = serializers.CharField(source="question.correct_option", read_only=True)
    explanation = serializers.CharField(source="question.explanation", read_only=True)

    class Meta:
        model = QuizAttemptAnswer
        fields = ["answer_id", "question", "question_text", "selected_option", "correct_option", "is_correct", "explanation"]


class QuizAttemptSerializer(serializers.ModelSerializer):
    """Serializes QUIZ ATTEMPTS with nested graded answer review."""

    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    answers = QuizAttemptAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = QuizAttempt
        fields = [
            "attempt_id",
            "student",
            "quiz",
            "quiz_title",
            "score",
            "total_marks",
            "percentage",
            "time_taken_sec",
            "attempted_at",
            "answers",
        ]


class LearningHistorySerializer(serializers.ModelSerializer):
    """Serializes LEARNING HISTORY activity rows."""

    activity_label = serializers.CharField(source="get_activity_type_display", read_only=True)

    class Meta:
        model = LearningHistory
        fields = ["history_id", "student", "activity_type", "activity_label", "reference_id", "activity_detail", "duration_sec", "activity_time"]
