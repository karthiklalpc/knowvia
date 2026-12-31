"""REST API views powering the Knowvia Student Portal (Web & Mobile App)."""

from decimal import Decimal
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.models import StudentRemark
from apps.accounts.serializers import StudentRemarkSerializer, get_or_create_user_profile
from apps.learning.models import Chapter, DoubtLog, RecordedClass, SchoolClass, Subject
from apps.learning.serializers import (
    ChapterSerializer,
    RecordedClassSerializer,
    SchoolClassSerializer,
    SubjectSerializer,
)
from .models import (
    AIResponse,
    ChapterProgress,
    LearningHistory,
    Quiz,
    StudentQuestion,
    StudentSubject,
)
from .serializers import (
    ChapterProgressSerializer,
    LearningHistorySerializer,
    QuizAttemptSerializer,
    QuizSerializer,
    StudentProfileSerializer,
    StudentQuestionSerializer,
    StudentSubjectSerializer,
)
from .services import (
    compute_study_summary,
    generate_ai_tutor_answer,
    get_or_create_student_profile,
    grade_and_save_quiz_attempt,
    log_learning_activity,
)


class StudentDashboardApiView(APIView):
    """Returns the complete Student Module dashboard payload from PostgreSQL."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Aggregate profile, summary stats, subjects, chapters, AI Q&A, quizzes, history, and remarks."""
        sp = get_or_create_student_profile(request.user)
        up = get_or_create_user_profile(request.user)

        selected_subjects = StudentSubject.objects.select_related("subject").filter(student=sp)
        chapters = Chapter.objects.select_related("subject").prefetch_related("topics").all()
        progress_map = {
            p.chapter_id: p
            for p in ChapterProgress.objects.filter(student=sp)
        }
        chapter_data = []
        for ch in chapters:
            serialized = ChapterSerializer(ch).data
            prog = progress_map.get(ch.id)
            serialized["progress"] = {
                "status": prog.status if prog else ChapterProgress.Status.NOT_STARTED,
                "status_label": prog.get_status_display() if prog else "Not Started",
                "completion_percent": float(prog.completion_percent) if prog else 0,
            }
            chapter_data.append(serialized)

        questions = (
            StudentQuestion.objects.select_related("subject", "chapter")
            .prefetch_related("ai_responses")
            .filter(student=sp)[:20]
        )
        quizzes = Quiz.objects.select_related("chapter").prefetch_related("questions").all()
        attempts = QuizAttemptSerializer(sp.quiz_attempts.select_related("quiz").prefetch_related("answers__question")[:15], many=True).data
        history = LearningHistory.objects.filter(student=sp)[:25]
        published_classes = RecordedClass.objects.select_related("institute", "chapter", "teacher").filter(
            status=RecordedClass.Status.PUBLISHED
        )
        remarks = StudentRemark.objects.select_related("teacher").filter(student=up)

        return Response(
            {
                "student_profile": StudentProfileSerializer(sp).data,
                "study_summary": compute_study_summary(sp),
                "selected_subjects": StudentSubjectSerializer(selected_subjects, many=True).data,
                "selected_subject_ids": [ss.subject_id for ss in selected_subjects],
                "all_subjects": SubjectSerializer(Subject.objects.all(), many=True).data,
                "all_classes": SchoolClassSerializer(SchoolClass.objects.filter(is_active=True), many=True).data,
                "chapters": chapter_data,
                "questions": StudentQuestionSerializer(questions, many=True).data,
                "quizzes": QuizSerializer(quizzes, many=True).data,
                "quiz_attempts": attempts,
                "learning_history": LearningHistorySerializer(history, many=True).data,
                "published_classes": RecordedClassSerializer(published_classes, many=True).data,
                "teacher_remarks": StudentRemarkSerializer(remarks, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class StudentProfileApiView(APIView):
    """Allows a student to view and update their STUDENT PROFILE record."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Return the signed-in student's profile."""
        return Response(StudentProfileSerializer(get_or_create_student_profile(request.user)).data)

    def patch(self, request):
        """Update name, DOB, gender, class, school name, preferred language, or photo path."""
        sp = get_or_create_student_profile(request.user)
        serializer = StudentProfileSerializer(sp, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Keep Django User name and UserProfile.school_class aligned.
        if "full_name" in request.data and sp.full_name:
            parts = sp.full_name.strip().split(None, 1)
            request.user.first_name = parts[0]
            request.user.last_name = parts[1] if len(parts) > 1 else ""
            request.user.save(update_fields=["first_name", "last_name"])
        if "school_class" in request.data:
            up = get_or_create_user_profile(request.user)
            up.school_class = sp.school_class
            up.save(update_fields=["school_class"])

        return Response(serializer.data, status=status.HTTP_200_OK)


class StudentSubjectToggleApiView(APIView):
    """Adds or removes a Subject inside a student's STUDENT SUBJECTS selections."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Toggle the selected status for the given subject ID."""
        sp = get_or_create_student_profile(request.user)
        subject = get_object_or_404(Subject, pk=request.data.get("subject_id"))
        existing = StudentSubject.objects.filter(student=sp, subject=subject).first()
        if existing:
            existing.delete()
            selected = False
        else:
            StudentSubject.objects.create(student=sp, subject=subject)
            selected = True
        return Response({"subject_id": subject.id, "selected": selected}, status=status.HTTP_200_OK)


class StudentAskQuestionApiView(APIView):
    """Accepts a text/voice/image question, generates an AI Response, and logs Learning History."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Create StudentQuestion + AIResponse + DoubtLog + LearningHistory atomically."""
        sp = get_or_create_student_profile(request.user)
        question_text = (request.data.get("question_text") or "").strip()
        if not question_text:
            return Response({"detail": "Please enter your question."}, status=status.HTTP_400_BAD_REQUEST)

        question_type = request.data.get("question_type") or StudentQuestion.QuestionType.TEXT
        if question_type not in {"text", "voice", "image"}:
            question_type = StudentQuestion.QuestionType.TEXT
        language = request.data.get("language") or sp.preferred_language
        chapter = Chapter.objects.filter(pk=request.data.get("chapter")).first()
        subject = Subject.objects.filter(pk=request.data.get("subject")).first() or (chapter.subject if chapter else Subject.objects.first())

        sq = StudentQuestion.objects.create(
            student=sp,
            subject=subject,
            chapter=chapter,
            question_type=question_type,
            question_text=question_text,
            voice_file=(request.data.get("voice_file") or "").strip(),
            image_file=(request.data.get("image_file") or "").strip(),
            language=language,
        )
        answer_text = generate_ai_tutor_answer(question_text, language, chapter)
        AIResponse.objects.create(
            question=sq,
            character_name="Knowvia AI Tutor",
            answer_text=answer_text,
            language=language,
        )

        # Mirror into DoubtLog so Teachers & Admins also see it in their monitoring tabs.
        DoubtLog.objects.create(
            student=request.user,
            chapter=chapter,
            question_text=question_text,
            input_mode="photo" if question_type == "image" else question_type,
            explanation_level=get_or_create_user_profile(request.user).learning_level,
            ai_summary=answer_text[:240],
            is_resolved=True,
        )

        activity_type = LearningHistory.ActivityType.VOICE if question_type == "voice" else LearningHistory.ActivityType.QUESTION
        log_learning_activity(sp, activity_type, f"Asked: {question_text[:80]}", sq.question_id, 120)

        return Response(StudentQuestionSerializer(sq).data, status=status.HTTP_201_CREATED)


class StudentChapterProgressApiView(APIView):
    """Updates CHAPTER PROGRESS status & percentage and appends a chapter_view history row."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Upsert the student's progress for the requested chapter."""
        sp = get_or_create_student_profile(request.user)
        chapter = get_object_or_404(Chapter, pk=request.data.get("chapter_id"))
        status_val = request.data.get("status") or ChapterProgress.Status.IN_PROGRESS
        pct_raw = request.data.get("completion_percent")

        if status_val == ChapterProgress.Status.COMPLETED:
            pct = Decimal("100.00")
        elif status_val == ChapterProgress.Status.NOT_STARTED:
            pct = Decimal("0.00")
        else:
            pct = Decimal(str(max(0, min(100, float(pct_raw if pct_raw is not None else 50)))))

        cp, _ = ChapterProgress.objects.update_or_create(
            student=sp,
            chapter=chapter,
            defaults={
                "status": status_val,
                "completion_percent": pct,
                "completed_at": timezone.now() if status_val == ChapterProgress.Status.COMPLETED else None,
            },
        )
        log_learning_activity(
            sp,
            LearningHistory.ActivityType.CHAPTER_VIEW,
            f"Updated Ch. {chapter.number}: {chapter.title} ({cp.get_status_display()} - {pct}%)",
            chapter.id,
            180,
        )
        return Response(ChapterProgressSerializer(cp).data, status=status.HTTP_200_OK)


class StudentSubmitQuizApiView(APIView):
    """Grades a student's MCQ quiz attempt and returns full explanation feedback."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, quiz_id: int):
        """Validate answers map, persist QuizAttempt + answers, and return graded review."""
        sp = get_or_create_student_profile(request.user)
        quiz = get_object_or_404(Quiz.objects.prefetch_related("questions"), pk=quiz_id)
        answers = request.data.get("answers") or {}
        time_taken = int(request.data.get("time_taken_sec") or 0)
        attempt = grade_and_save_quiz_attempt(sp, quiz, answers, time_taken_sec=time_taken)
        return Response(QuizAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)


class StudentLogVideoApiView(APIView):
    """Logs a watched recorded class video inside LEARNING HISTORY."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Record video watch activity for the signed-in student."""
        sp = get_or_create_student_profile(request.user)
        video = get_object_or_404(RecordedClass, pk=request.data.get("video_id"))
        duration = int(request.data.get("duration_sec") or (video.duration_minutes * 60))
        entry = log_learning_activity(
            sp,
            LearningHistory.ActivityType.VIDEO,
            f"Watched '{video.title}'",
            video.id,
            duration,
        )
        return Response(LearningHistorySerializer(entry).data, status=status.HTTP_201_CREATED)
