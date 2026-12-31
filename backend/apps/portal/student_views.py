"""Web views powering the upgraded 7-tab Knowvia Student Portal (/portal/)."""

from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.accounts.models import StudentRemark
from apps.accounts.serializers import get_or_create_user_profile
from apps.learning.models import Chapter, DoubtLog, RecordedClass, SchoolClass, Subject
from apps.students.models import (
    AIResponse,
    ChapterProgress,
    LanguageChoice,
    LearningHistory,
    Quiz,
    StudentQuestion,
    StudentSubject,
)
from apps.students.services import (
    compute_study_summary,
    generate_ai_tutor_answer,
    get_or_create_student_profile,
    grade_and_save_quiz_attempt,
    log_learning_activity,
)


@login_required
def student_portal_view(request):
    """Render the 7-tab Dark Teal Glassmorphism Student Portal."""
    profile = get_or_create_user_profile(request.user)
    sp = get_or_create_student_profile(request.user)

    selected_subject_ids = set(
        StudentSubject.objects.filter(student=sp).values_list("subject_id", flat=True)
    )
    all_subjects = Subject.objects.all()
    all_classes = SchoolClass.objects.filter(is_active=True)

    progress_map = {p.chapter_id: p for p in ChapterProgress.objects.filter(student=sp)}
    chapters_with_progress = []
    for ch in Chapter.objects.select_related("subject").prefetch_related("topics").all():
        prog = progress_map.get(ch.id)
        chapters_with_progress.append({
            "chapter": ch,
            "status": prog.status if prog else ChapterProgress.Status.NOT_STARTED,
            "status_label": prog.get_status_display() if prog else "Not Started",
            "percent": round(float(prog.completion_percent)) if prog else 0,
        })

    questions = (
        StudentQuestion.objects.select_related("subject", "chapter")
        .prefetch_related("ai_responses")
        .filter(student=sp)[:15]
    )
    quizzes = Quiz.objects.select_related("chapter").prefetch_related("questions").all()
    attempts = sp.quiz_attempts.select_related("quiz").prefetch_related("answers__question")[:10]
    history = LearningHistory.objects.filter(student=sp)[:25]
    published_classes = RecordedClass.objects.select_related("institute", "chapter", "teacher").filter(
        status=RecordedClass.Status.PUBLISHED
    )
    teacher_remarks = StudentRemark.objects.select_related("teacher").filter(student=profile)

    return render(
        request,
        "portal/member_dashboard.html",
        {
            "profile": profile,
            "sp": sp,
            "summary": compute_study_summary(sp),
            "all_subjects": all_subjects,
            "selected_subject_ids": selected_subject_ids,
            "all_classes": all_classes,
            "chapters_with_progress": chapters_with_progress,
            "chapters": Chapter.objects.select_related("subject").all(),
            "questions": questions,
            "quizzes": quizzes,
            "attempts": attempts,
            "history": history,
            "published_classes": published_classes,
            "teacher_remarks": teacher_remarks,
            "db_info": {
                "engine": "PostgreSQL" if "postgres" in connection.vendor else connection.vendor.title(),
                "name": connection.settings_dict.get("NAME", "knowvia_db"),
                "port": connection.settings_dict.get("PORT", "5433"),
            },
            "active_tab": request.GET.get("tab", "overview"),
        },
    )


@login_required
def student_ask_web_view(request):
    """Save a StudentQuestion, generate an instant Malayalam/English AIResponse, and log history."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        question_text = request.POST.get("question_text", "").strip()
        if not question_text:
            messages.error(request, "Please type your question first.")
            return redirect("/portal/?tab=tutor")

        qtype = request.POST.get("question_type", "text")
        if qtype not in {"text", "voice", "image"}:
            qtype = "text"
        language = request.POST.get("language", sp.preferred_language)
        if language not in {LanguageChoice.MALAYALAM, LanguageChoice.ENGLISH}:
            language = LanguageChoice.MALAYALAM
        chapter = Chapter.objects.filter(pk=request.POST.get("chapter") or None).first()
        subject = Subject.objects.filter(pk=request.POST.get("subject") or None).first() or (
            chapter.subject if chapter else Subject.objects.first()
        )

        sq = StudentQuestion.objects.create(
            student=sp,
            subject=subject,
            chapter=chapter,
            question_type=qtype,
            question_text=question_text,
            voice_file=request.POST.get("voice_file", "").strip(),
            image_file=request.POST.get("image_file", "").strip(),
            language=language,
        )
        answer = generate_ai_tutor_answer(question_text, language, chapter)
        AIResponse.objects.create(
            question=sq,
            character_name="Knowvia AI Tutor",
            answer_text=answer,
            language=language,
        )
        DoubtLog.objects.create(
            student=request.user,
            chapter=chapter,
            question_text=question_text,
            input_mode="photo" if qtype == "image" else qtype,
            explanation_level=get_or_create_user_profile(request.user).learning_level,
            ai_summary=answer[:240],
            is_resolved=True,
        )
        atype = LearningHistory.ActivityType.VOICE if qtype == "voice" else LearningHistory.ActivityType.QUESTION
        log_learning_activity(sp, atype, f"Asked: {question_text[:80]}", sq.question_id, 120)
        messages.success(request, "AI Tutor answered your question!")
    return redirect("/portal/?tab=tutor")


@login_required
def student_toggle_subject_web_view(request, subject_id: int):
    """Toggle a subject selection in STUDENT SUBJECTS."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        subject = get_object_or_404(Subject, pk=subject_id)
        existing = StudentSubject.objects.filter(student=sp, subject=subject).first()
        if existing:
            existing.delete()
            messages.info(request, f"Removed {subject.name} from your subjects.")
        else:
            StudentSubject.objects.create(student=sp, subject=subject)
            messages.success(request, f"Added {subject.name} to your subjects.")
    return redirect("/portal/?tab=chapters")


@login_required
def student_update_progress_web_view(request, chapter_id: int):
    """Update a student's CHAPTER PROGRESS status and percentage from the web portal."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        chapter = get_object_or_404(Chapter, pk=chapter_id)
        status_val = request.POST.get("status", ChapterProgress.Status.IN_PROGRESS)
        if status_val == ChapterProgress.Status.COMPLETED:
            pct = Decimal("100.00")
        elif status_val == ChapterProgress.Status.NOT_STARTED:
            pct = Decimal("0.00")
        else:
            raw = request.POST.get("completion_percent", "50").strip()
            pct = Decimal(str(max(0, min(100, int(raw) if raw.isdigit() else 50))))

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
        messages.success(request, f"Progress updated for Ch. {chapter.number}.")
    return redirect("/portal/?tab=chapters")


@login_required
def student_submit_quiz_web_view(request, quiz_id: int):
    """Grade an MCQ quiz attempt submitted from the web Student Portal."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        quiz = get_object_or_404(Quiz.objects.prefetch_related("questions"), pk=quiz_id)
        answers = {}
        for q in quiz.questions.all():
            answers[str(q.question_id)] = request.POST.get(f"q_{q.question_id}", "")
        time_raw = request.POST.get("time_taken_sec", "60").strip()
        time_taken = int(time_raw) if time_raw.isdigit() else 60
        attempt = grade_and_save_quiz_attempt(sp, quiz, answers, time_taken_sec=time_taken)
        messages.success(
            request,
            f"Quiz completed! Score: {attempt.score}/{attempt.total_marks} ({attempt.percentage}%)",
        )
    return redirect("/portal/?tab=quizzes")


@login_required
def student_log_video_web_view(request, video_id: int):
    """Mark a recorded video class as watched inside LEARNING HISTORY."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        video = get_object_or_404(RecordedClass, pk=video_id)
        log_learning_activity(
            sp,
            LearningHistory.ActivityType.VIDEO,
            f"Watched '{video.title}'",
            video.id,
            video.duration_minutes * 60,
        )
        messages.success(request, f"Logged '{video.title}' in your learning history.")
    return redirect("/portal/?tab=classes")


@login_required
def student_update_profile_web_view(request):
    """Update STUDENT PROFILE attributes (including Malayalam/English preference)."""
    if request.method == "POST":
        sp = get_or_create_student_profile(request.user)
        sp.full_name = request.POST.get("full_name", sp.full_name).strip() or sp.full_name
        dob = request.POST.get("date_of_birth", "").strip()
        sp.date_of_birth = dob or None
        sp.gender = request.POST.get("gender", "").strip()
        sp.school_class = SchoolClass.objects.filter(pk=request.POST.get("school_class") or None).first()
        sp.school_name = request.POST.get("school_name", "").strip()
        lang = request.POST.get("preferred_language", LanguageChoice.MALAYALAM)
        sp.preferred_language = lang if lang in {LanguageChoice.MALAYALAM, LanguageChoice.ENGLISH} else LanguageChoice.MALAYALAM
        sp.profile_photo = request.POST.get("profile_photo", "").strip()
        sp.save()

        parts = sp.full_name.split(None, 1)
        request.user.first_name = parts[0] if parts else ""
        request.user.last_name = parts[1] if len(parts) > 1 else ""
        request.user.save(update_fields=["first_name", "last_name"])

        up = get_or_create_user_profile(request.user)
        up.school_class = sp.school_class
        up.save(update_fields=["school_class"])
        messages.success(request, "Student profile updated!")
    return redirect("/portal/?tab=profile")
