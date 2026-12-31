"""Shared helpers for StudentProfile provisioning, AI Tutor explanations, and seeding."""

from decimal import Decimal
from django.contrib.auth.models import User
from django.db.models import Sum
from django.utils import timezone
from apps.accounts.models import UserProfile
from apps.learning.models import Chapter, SchoolClass, Subject, Topic
from .models import (
    AIResponse,
    ChapterProgress,
    LanguageChoice,
    LearningHistory,
    Quiz,
    QuizAttempt,
    QuizAttemptAnswer,
    QuizQuestion,
    StudentProfile,
    StudentQuestion,
    StudentSubject,
)


def get_or_create_student_profile(user: User) -> StudentProfile:
    """Ensure any authenticated learner has a StudentProfile row in PostgreSQL."""
    up, _ = UserProfile.objects.get_or_create(user=user, defaults={"role": UserProfile.Role.STUDENT})
    sp, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name().strip() or user.username,
            "school_class": up.school_class or SchoolClass.objects.first(),
            "school_name": up.institute.name if up.institute else "Knowvia Model Academy",
            "preferred_language": LanguageChoice.MALAYALAM,
        },
    )
    return sp


def generate_ai_tutor_answer(question_text: str, language: str, chapter: Chapter | None = None) -> str:
    """Generate a syllabus-aware step-by-step AI Tutor explanation in Malayalam or English."""
    q_lower = (question_text or "").lower()

    # Search curated Topic notes matching the question or selected chapter.
    topic = None
    if chapter is not None:
        topic = chapter.topics.first()
        for t in chapter.topics.all():
            if any(word in q_lower for word in t.title.lower().split() if len(word) > 3):
                topic = t
                break
    else:
        for t in Topic.objects.select_related("chapter").all():
            if any(word in q_lower for word in t.title.lower().split() if len(word) > 3):
                topic = t
                chapter = t.chapter
                break

    if language == LanguageChoice.MALAYALAM:
        if topic:
            formula = f"\nപ്രധാന സൂത്രവാക്യം (Formula): {topic.key_formula}" if topic.key_formula else ""
            return (
                f"ചോദ്യം മനസ്സിലാക്കി: \"{question_text}\"\n"
                f"അധ്യായം: {topic.chapter.number}. {topic.chapter.title} ({topic.title})\n\n"
                f"ലളിതമായ വിശദീകരണം:\n{topic.curated_notes}{formula}\n\n"
                "പഠന ടിപ്പ്: ഈ ആശയം ഒരു ദൈനംദിന ഉദാഹരണവുമായി ബന്ധപ്പെടുത്തി ക്വിസ് എഴുതി നോക്കൂ!"
            )
        return (
            f"നിങ്ങളുടെ ചോദ്യം: \"{question_text}\"\n\n"
            "ഘട്ടം 1: ചോദ്യത്തിലെ പ്രധാന ശാസ്ത്രീയ ആശയവും തന്നിട്ടുള്ള വിലകളും കണ്ടെത്തുക.\n"
            "ഘട്ടം 2: അനുയോജ്യമായ CBSE Class 10 Science സൂത്രവാക്യം തിരഞ്ഞെടുക്കുക.\n"
            "ഘട്ടം 3: ഉത്തരത്തിന്റെ യൂണിറ്റും കണക്കുകൂട്ടലും ഒരിക്കൽ കൂടി പരിശോധിക്കുക."
        )

    if topic:
        formula = f"\nKey Formula: {topic.key_formula}" if topic.key_formula else ""
        return (
            f"Understanding your question: \"{question_text}\"\n"
            f"Chapter {topic.chapter.number}: {topic.chapter.title} — {topic.title}\n\n"
            f"Step-by-step explanation:\n{topic.curated_notes}{formula}\n\n"
            "Study tip: Try the chapter practice quiz next to check your understanding!"
        )
    return (
        f"Question received: \"{question_text}\"\n\n"
        "Step 1: Identify the core concept, given values, and what needs to be found.\n"
        "Step 2: Apply the matching CBSE Class 10 Science rule or formula step by step.\n"
        "Step 3: Double-check units and verify why the answer makes physical sense."
    )


def log_learning_activity(
    student: StudentProfile,
    activity_type: str,
    detail: str,
    reference_id: int | None = None,
    duration_sec: int = 0,
) -> LearningHistory:
    """Append an activity entry to the student's LEARNING HISTORY table."""
    return LearningHistory.objects.create(
        student=student,
        activity_type=activity_type,
        reference_id=reference_id,
        activity_detail=detail[:255],
        duration_sec=max(0, int(duration_sec)),
    )


def compute_study_summary(student: StudentProfile) -> dict:
    """Compute live study minutes, streak days, quiz average, and chapter stats for a student."""
    total_sec = student.learning_history.aggregate(total=Sum("duration_sec"))["total"] or 0
    recent_dates = {
        dt.date()
        for dt in student.learning_history.values_list("activity_time", flat=True)[:60]
    }
    streak = 0
    cursor = timezone.localdate()
    while cursor in recent_dates:
        streak += 1
        cursor = cursor - timezone.timedelta(days=1)
    if streak == 0 and recent_dates:
        streak = 1

    attempts = student.quiz_attempts.all()
    avg_quiz = round(sum(float(a.percentage) for a in attempts) / len(attempts)) if attempts else 0
    progress_items = student.chapter_progress_items.all()
    completed_chapters = sum(1 for p in progress_items if p.status == ChapterProgress.Status.COMPLETED)

    return {
        "study_minutes": round(total_sec / 60),
        "streak_days": streak,
        "quizzes_taken": len(attempts),
        "avg_quiz_score": avg_quiz,
        "completed_chapters": completed_chapters,
        "questions_asked": student.questions.count(),
    }


def grade_and_save_quiz_attempt(
    student: StudentProfile,
    quiz: Quiz,
    selected_answers: dict[str, str],
    time_taken_sec: int = 0,
) -> QuizAttempt:
    """Grade MCQ answers, save QuizAttempt + QuizAttemptAnswer rows, and update history/progress."""
    questions = list(quiz.questions.all())
    total_marks = len(questions)
    score = 0

    attempt = QuizAttempt.objects.create(
        student=student,
        quiz=quiz,
        score=0,
        total_marks=total_marks,
        percentage=Decimal("0.00"),
        time_taken_sec=max(0, int(time_taken_sec)),
    )

    for q in questions:
        chosen = str(selected_answers.get(str(q.question_id), "")).strip().upper()[:1]
        is_correct = chosen == q.correct_option
        if is_correct:
            score += 1
        QuizAttemptAnswer.objects.create(
            attempt=attempt,
            question=q,
            selected_option=chosen or "-",
            is_correct=is_correct,
        )

    pct = round((score / total_marks) * 100, 2) if total_marks > 0 else 0
    attempt.score = score
    attempt.total_marks = total_marks
    attempt.percentage = Decimal(str(pct))
    attempt.save(update_fields=["score", "total_marks", "percentage"])

    # Update chapter progress automatically when the student completes a chapter quiz.
    cp, _ = ChapterProgress.objects.get_or_create(student=student, chapter=quiz.chapter)
    if pct > float(cp.completion_percent):
        cp.completion_percent = Decimal(str(pct))
    cp.status = ChapterProgress.Status.COMPLETED if pct >= 80 else ChapterProgress.Status.IN_PROGRESS
    if cp.status == ChapterProgress.Status.COMPLETED and cp.completed_at is None:
        cp.completed_at = timezone.now()
    cp.save()

    log_learning_activity(
        student=student,
        activity_type=LearningHistory.ActivityType.QUIZ,
        reference_id=attempt.attempt_id,
        detail=f"Completed '{quiz.title}' — {score}/{total_marks} ({pct}%)",
        duration_sec=max(30, int(time_taken_sec)),
    )
    return attempt


def seed_student_module_data():
    """Idempotently seed StudentProfile, subjects, quizzes, AI Q&A, progress, and history."""
    subject = Subject.objects.first()
    chapters = {c.number: c for c in Chapter.objects.all()}
    if not subject or not chapters:
        return

    # 1. Seed Quizzes & MCQ Questions
    ch_elec = chapters.get(11) or next(iter(chapters.values()))
    ch_light = chapters.get(9) or next(iter(chapters.values()))

    quiz_1, _ = Quiz.objects.get_or_create(
        chapter=ch_elec,
        title="Electricity & Ohm's Law Quiz",
        defaults={"description": "Test your grasp of voltage, current, resistance, and power.", "total_marks": 3},
    )
    if not quiz_1.questions.exists():
        QuizQuestion.objects.bulk_create([
            QuizQuestion(
                quiz=quiz_1,
                question_text="According to Ohm's Law, which formula correctly relates V, I, and R?",
                option_a="V = I / R",
                option_b="V = I × R",
                option_c="R = V × I",
                option_d="I = V × R",
                correct_option="B",
                explanation="At constant temperature, potential difference V is directly proportional to current I: V = I × R.",
            ),
            QuizQuestion(
                quiz=quiz_1,
                question_text="If V = 12 V and R = 4 Ω, what is the electric current I?",
                option_a="48 A",
                option_b="8 A",
                option_c="3 A",
                option_d="0.33 A",
                correct_option="C",
                explanation="Using I = V / R = 12 / 4 = 3 A.",
            ),
            QuizQuestion(
                quiz=quiz_1,
                question_text="What is the SI unit of electric resistance?",
                option_a="Volt",
                option_b="Ampere",
                option_c="Watt",
                option_d="Ohm (Ω)",
                correct_option="D",
                explanation="Resistance is measured in Ohms (Ω).",
            ),
        ])
        quiz_1.total_marks = 3
        quiz_1.save(update_fields=["total_marks"])

    quiz_2, _ = Quiz.objects.get_or_create(
        chapter=ch_light,
        title="Light: Reflection & Refraction Quick Check",
        defaults={"description": "Practice mirror formula and refraction concepts.", "total_marks": 2},
    )
    if not quiz_2.questions.exists():
        QuizQuestion.objects.bulk_create([
            QuizQuestion(
                quiz=quiz_2,
                question_text="Which equation is the spherical mirror formula?",
                option_a="1/f = 1/v + 1/u",
                option_b="1/f = 1/v - 1/u",
                option_c="f = u + v",
                option_d="f = u × v",
                correct_option="A",
                explanation="The mirror formula relates focal length f, image distance v, and object distance u as 1/f = 1/v + 1/u.",
            ),
            QuizQuestion(
                quiz=quiz_2,
                question_text="Why does a pencil appear bent in water?",
                option_a="Reflection",
                option_b="Refraction",
                option_c="Dispersion",
                option_d="Diffraction",
                correct_option="B",
                explanation="Light rays bend when passing from water to air, causing refraction.",
            ),
        ])
        quiz_2.total_marks = 2
        quiz_2.save(update_fields=["total_marks"])

    # 2. Seed StudentProfile & starter data for all student users
    for user in User.objects.filter(knowvia_profile__role=UserProfile.Role.STUDENT):
        sp = get_or_create_student_profile(user)
        StudentSubject.objects.get_or_create(student=sp, subject=subject)

        if not sp.chapter_progress_items.exists():
            ChapterProgress.objects.get_or_create(
                student=sp,
                chapter=ch_elec,
                defaults={"status": ChapterProgress.Status.IN_PROGRESS, "completion_percent": Decimal("72.50")},
            )
            ChapterProgress.objects.get_or_create(
                student=sp,
                chapter=ch_light,
                defaults={"status": ChapterProgress.Status.NOT_STARTED, "completion_percent": Decimal("0.00")},
            )

        if not sp.questions.exists():
            sq = StudentQuestion.objects.create(
                student=sp,
                subject=subject,
                chapter=ch_elec,
                question_type=StudentQuestion.QuestionType.TEXT,
                question_text="Explain Ohm's Law with a simple everyday example.",
                language=sp.preferred_language,
            )
            AIResponse.objects.create(
                question=sq,
                character_name="Knowvia AI Tutor",
                answer_text=generate_ai_tutor_answer(sq.question_text, sq.language, ch_elec),
                language=sq.language,
            )

        if not sp.learning_history.exists():
            log_learning_activity(sp, LearningHistory.ActivityType.CHAPTER_VIEW, f"Opened Ch. {ch_elec.number}: {ch_elec.title}", ch_elec.id, 420)
            log_learning_activity(sp, LearningHistory.ActivityType.QUESTION, "Asked about Ohm's Law with everyday example", None, 180)
            log_learning_activity(sp, LearningHistory.ActivityType.VIDEO, "Watched Ohm's Law Live Circuit Visuals", None, 900)
