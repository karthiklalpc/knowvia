"""Reusable data aggregation helpers for the Knowvia home page and dashboard."""

from django.db.models import Avg, Count
from apps.accounts.models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile
from apps.learning.models import (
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


def get_home_context() -> dict:
    """Build static workflow content plus live PostgreSQL counts for the home page."""
    return {
        "metrics": {
            "institutes": Institute.objects.filter(is_active=True).count(),
            "chapters": Chapter.objects.count(),
            "classes": RecordedClass.objects.filter(status=RecordedClass.Status.PUBLISHED).count(),
            "doubts": DoubtLog.objects.count(),
        },
        "roles": [
            {"code": "S", "title": "Student", "color": "orange", "description": "Asks doubts by text, voice, or photo, studies recorded classes, practises, and tracks progress."},
            {"code": "T", "title": "Teacher", "color": "emerald", "description": "Uploads and organises recorded classes with optional timestamp checkpoints and questions."},
            {"code": "I", "title": "Institute Admin", "color": "plum", "description": "Manages institute teachers, students, curriculum chapters, and class publishing."},
            {"code": "P", "title": "Platform Admin", "color": "orange", "description": "Manages institutes, roles, permissions, global platform settings, and monitoring."},
            {"code": "P", "title": "Parent", "color": "emerald", "description": "Optional read-only visibility into permitted student learning progress."},
        ],
        "workflow_steps": [
            {"num": 1, "color": "orange", "title": "Open & Sign In", "text": "Android, web, or Chrome extension loads profile and institute access."},
            {"num": 2, "color": "emerald", "title": "Ask a Doubt", "text": "Type a question, record voice audio, or upload a photo."},
            {"num": 3, "color": "plum", "title": "Convert Input", "text": "Speech-to-text or OCR extracts clean question text quickly."},
            {"num": 4, "color": "orange", "title": "Understand", "text": "AI detects subject, chapter, key values, and CBSE syllabus scope."},
            {"num": 5, "color": "emerald", "title": "Build Lesson", "text": "Reuses curated notes or creates a structured step-by-step lesson."},
            {"num": 6, "color": "plum", "title": "Voice & Visuals", "text": "Narration stays synced with diagrams, equations, and tutor states."},
            {"num": 7, "color": "orange", "title": "Interact", "text": "Pause, replay, ask follow-ups, or request a simpler example."},
            {"num": 8, "color": "emerald", "title": "Save Record", "text": "Doubt history and chapter progress sync across every platform."},
        ],
        "levels": [
            {
                "key": "beginner",
                "title": "Beginner",
                "accent": "orange",
                "summary": "Everyday examples, short sentences, simple vocabulary, and extra visual support.",
                "ohms_text": "Imagine water flowing through a pipe: Voltage (V) is the push, Current (I) is the water flow, and Resistance (R) is how narrow the pipe is.",
            },
            {
                "key": "intermediate",
                "title": "Intermediate",
                "accent": "emerald",
                "summary": "Scientific definitions, step-by-step reasoning, equations, and worked examples.",
                "ohms_text": "At constant temperature, current (I) through a metallic conductor is directly proportional to potential difference (V): V = I x R.",
            },
            {
                "key": "advanced",
                "title": "Advanced / Pro",
                "accent": "plum",
                "summary": "Deeper conceptual links, detailed derivations, graphs, and real-world applications.",
                "ohms_text": "Ohmic conductors yield a linear V-I graph whose slope equals resistance R = rho * (L / A), valid while temperature and lattice scattering remain stable.",
            },
        ],
        "wrong_answer_loop": [
            {"num": 1, "color": "orange", "title": "Hint First", "text": "Give a guiding hint before showing the full answer."},
            {"num": 2, "color": "emerald", "title": "Retry", "text": "Let the student attempt the question again."},
            {"num": 3, "color": "plum", "title": "Find Mistake", "text": "Pinpoint the exact misconception in reasoning."},
            {"num": 4, "color": "orange", "title": "Explain", "text": "Explain why it was wrong and teach the right rule."},
            {"num": 5, "color": "emerald", "title": "Check", "text": "Confirm understanding or offer another example."},
        ],
        "platforms": [
            {"label": "Android App", "color": "orange", "stack": "React Native + Expo"},
            {"label": "Laptop Web App", "color": "emerald", "stack": "Django + React Native Web"},
            {"label": "Chrome Extension", "color": "plum", "stack": "YouTube Companion"},
            {"label": "Admin Portal", "color": "orange", "stack": "PostgreSQL Dashboard"},
        ],
        "featured_chapters": Chapter.objects.select_related("subject").all()[:5],
    }


def get_dashboard_summary() -> dict:
    """Query PostgreSQL to compute full KPI totals, breakdowns, and record lists for the Admin Suite."""
    profiles = (
        UserProfile.objects.select_related("user", "institute", "school_class")
        .prefetch_related("assigned_subjects")
        .all()
    )
    students = [p for p in profiles if p.role == UserProfile.Role.STUDENT]
    teachers = [p for p in profiles if p.role == UserProfile.Role.TEACHER]
    recorded_classes = RecordedClass.objects.select_related("institute", "chapter", "teacher").all()
    recent_doubts = DoubtLog.objects.select_related("student", "chapter").all()
    institutes = Institute.objects.annotate(class_count=Count("recorded_classes")).all()
    school_classes = (
        SchoolClass.objects.select_related("institute", "class_teacher")
        .prefetch_related("subjects")
        .annotate(student_count=Count("enrolled_students", distinct=True))
        .all()
    )
    subjects = Subject.objects.annotate(chapter_count=Count("chapters", distinct=True)).all()
    chapters = (
        Chapter.objects.select_related("subject")
        .prefetch_related("topics")
        .annotate(
            topic_count=Count("topics", distinct=True),
            class_count=Count("recorded_classes", distinct=True),
            doubt_count=Count("doubts", distinct=True),
        )
        .all()
    )
    topics = Topic.objects.select_related("chapter").all()
    progress_records = StudentProgress.objects.select_related("student", "chapter").all()
    teacher_assignments = TeacherClassAssignment.objects.select_related("teacher", "school_class", "subject").all()
    student_remarks = StudentRemark.objects.select_related("teacher", "student__user").all()
    teacher_profiles = TeacherProfile.objects.select_related("user").all()
    settings_list = PlatformSetting.objects.all()

    total_profiles = len(profiles) or 1
    role_counts = {
        role_value: sum(1 for p in profiles if p.role == role_value)
        for role_value, _ in UserProfile.Role.choices
    }
    role_breakdown = [
        {
            "key": role_value,
            "label": role_label,
            "count": role_counts[role_value],
            "percent": round((role_counts[role_value] / total_profiles) * 100),
        }
        for role_value, role_label in UserProfile.Role.choices
    ]

    total_doubts = recent_doubts.count() or 1
    level_breakdown = [
        {
            "key": lvl_value,
            "label": lvl_label,
            "count": recent_doubts.filter(explanation_level=lvl_value).count(),
            "percent": round((recent_doubts.filter(explanation_level=lvl_value).count() / total_doubts) * 100),
        }
        for lvl_value, lvl_label in DoubtLog.Level.choices
    ]

    total_videos = recorded_classes.count() or 1
    publishing_breakdown = [
        {
            "key": status_value,
            "label": status_label,
            "count": recorded_classes.filter(status=status_value).count(),
            "percent": round((recorded_classes.filter(status=status_value).count() / total_videos) * 100),
        }
        for status_value, status_label in RecordedClass.Status.choices
    ]

    avg_stats = progress_records.aggregate(avg_pct=Avg("completion_percent"), avg_score=Avg("quiz_score"))

    kpis = {
        "total_students": role_counts[UserProfile.Role.STUDENT],
        "students": role_counts[UserProfile.Role.STUDENT],
        "total_teachers": role_counts[UserProfile.Role.TEACHER],
        "teachers": role_counts[UserProfile.Role.TEACHER],
        "total_classes": school_classes.count(),
        "total_subjects": subjects.count(),
        "institutes": institutes.count(),
        "total_users": len(profiles),
        "blocked_users": sum(1 for p in profiles if not p.user.is_active),
        "chapters": chapters.count(),
        "topics": topics.count(),
        "total_videos": recorded_classes.count(),
        "published_classes": recorded_classes.filter(status=RecordedClass.Status.PUBLISHED).count(),
        "pending_classes": recorded_classes.filter(status=RecordedClass.Status.PENDING).count(),
        "doubts_total": recent_doubts.count(),
        "doubts_resolved": recent_doubts.filter(is_resolved=True).count(),
        "avg_progress": round(avg_stats["avg_pct"] or 0),
        "avg_quiz_score": round(avg_stats["avg_score"] or 0),
    }

    return {
        "kpis": kpis,
        "role_breakdown": role_breakdown,
        "level_breakdown": level_breakdown,
        "publishing_breakdown": publishing_breakdown,
        "profiles": profiles,
        "students": students,
        "teachers": teachers,
        "school_classes": school_classes,
        "subjects": subjects,
        "topics": topics,
        "progress_records": progress_records,
        "teacher_assignments": teacher_assignments,
        "teacher_profiles": teacher_profiles,
        "student_remarks": student_remarks,
        "recorded_classes": recorded_classes,
        "recent_doubts": recent_doubts,
        "institutes": institutes,
        "chapters": chapters,
        "settings": settings_list,
    }
