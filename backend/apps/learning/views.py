"""REST API endpoints for React Native Web/Mobile and the Knowvia Admin Dashboard."""

import csv
from django.http import HttpResponse
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import IsAdminOrReadOnly, IsKnowviaAdmin
from apps.accounts.serializers import UserProfileSerializer, get_or_create_user_profile
from apps.portal.services import get_dashboard_summary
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
from .serializers import (
    ChapterSerializer,
    DoubtLogSerializer,
    InstituteSerializer,
    PlatformSettingSerializer,
    RecordedClassSerializer,
    SchoolClassSerializer,
    StudentProgressSerializer,
    SubjectSerializer,
    TopicSerializer,
)


class PublicPlatformOverviewView(APIView):
    """Returns public landing-page highlights and curriculum stats (no login required)."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """Return public counts for institutes, chapters, classes, and core scope metadata."""
        return Response(
            {
                "platform": "Knowvia",
                "tagline": "AI-Based Personal Tutor",
                "initial_scope": "CBSE Class 10 Science",
                "stats": {
                    "institutes": Institute.objects.filter(is_active=True).count(),
                    "chapters": Chapter.objects.count(),
                    "published_classes": RecordedClass.objects.filter(status=RecordedClass.Status.PUBLISHED).count(),
                    "doubts_solved": DoubtLog.objects.filter(is_resolved=True).count(),
                },
                "levels": ["Beginner", "Intermediate", "Advanced / Pro"],
                "platforms": ["Android app", "Laptop web app", "Chrome extension", "Admin portal"],
            },
            status=status.HTTP_200_OK,
        )


class MemberDashboardView(APIView):
    """Returns chapters, published classes, and recent doubts for any signed-in Knowvia member."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Fetch learning content and the current user's doubt history from PostgreSQL."""
        chapters = Chapter.objects.select_related("subject").prefetch_related("topics").all()
        published_classes = RecordedClass.objects.select_related(
            "institute", "chapter", "teacher"
        ).filter(status=RecordedClass.Status.PUBLISHED)
        my_doubts = DoubtLog.objects.select_related("student", "chapter").filter(student=request.user)
        from apps.accounts.models import StudentRemark
        from apps.accounts.serializers import StudentRemarkSerializer

        my_profile = get_or_create_user_profile(request.user)
        remarks = StudentRemark.objects.select_related("teacher", "student__user").filter(student=my_profile)
        return Response(
            {
                "stats": {
                    "chapters": chapters.count(),
                    "published_classes": published_classes.count(),
                    "my_doubts": my_doubts.count(),
                    "remarks": remarks.count(),
                },
                "chapters": ChapterSerializer(chapters, many=True).data,
                "published_classes": RecordedClassSerializer(published_classes[:8], many=True).data,
                "my_doubts": DoubtLogSerializer(my_doubts[:8], many=True).data,
                "teacher_remarks": StudentRemarkSerializer(remarks, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class DashboardSummaryView(APIView):
    """Returns complete KPI metrics, management lists, and reports for the Admin Dashboard."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Verify admin access and return all live PostgreSQL admin datasets."""
        profile = get_or_create_user_profile(request.user)
        if not profile.is_admin_role():
            return Response(
                {"detail": "Admin permissions are required to view dashboard metrics."},
                status=status.HTTP_403_FORBIDDEN,
            )
        summary = get_dashboard_summary()
        return Response(
            {
                "kpis": summary["kpis"],
                "role_breakdown": summary["role_breakdown"],
                "level_breakdown": summary["level_breakdown"],
                "publishing_breakdown": summary["publishing_breakdown"],
                "students": UserProfileSerializer(summary["students"], many=True).data,
                "teachers": UserProfileSerializer(summary["teachers"], many=True).data,
                "users": UserProfileSerializer(summary["profiles"], many=True).data,
                "school_classes": SchoolClassSerializer(summary["school_classes"], many=True).data,
                "subjects": SubjectSerializer(summary["subjects"], many=True).data,
                "chapters": ChapterSerializer(summary["chapters"], many=True).data,
                "recent_classes": RecordedClassSerializer(summary["recorded_classes"], many=True).data,
                "recent_doubts": DoubtLogSerializer(summary["recent_doubts"], many=True).data,
                "progress_records": StudentProgressSerializer(summary["progress_records"], many=True).data,
                "institutes": InstituteSerializer(summary["institutes"], many=True).data,
                "settings": PlatformSettingSerializer(summary["settings"], many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminReportsApiView(APIView):
    """Returns structured JSON reports or downloadable CSV exports for admins."""

    permission_classes = [IsKnowviaAdmin]

    def get(self, request):
        """Return report summaries as JSON, or stream a CSV when `?export=` is provided."""
        export_type = request.query_params.get("export", "").strip().lower()
        if export_type in {"users", "doubts", "classes", "progress"}:
            return build_csv_report_response(export_type)

        summary = get_dashboard_summary()
        return Response(
            {
                "kpis": summary["kpis"],
                "role_breakdown": summary["role_breakdown"],
                "level_breakdown": summary["level_breakdown"],
                "publishing_breakdown": summary["publishing_breakdown"],
                "available_exports": ["users", "doubts", "classes", "progress"],
            },
            status=status.HTTP_200_OK,
        )


def build_csv_report_response(report_type: str) -> HttpResponse:
    """Build a downloadable CSV HttpResponse for the requested Knowvia dataset."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="knowvia_{report_type}_report.csv"'
    writer = csv.writer(response)

    if report_type == "users":
        writer.writerow(["Username", "Full Name", "Email", "Role", "Level", "Status", "Institute", "Class"])
        from apps.accounts.models import UserProfile

        for p in UserProfile.objects.select_related("user", "institute", "school_class").all():
            writer.writerow([
                p.user.username,
                p.user.get_full_name(),
                p.user.email,
                p.get_role_display(),
                p.get_learning_level_display(),
                "Active" if p.user.is_active else "Blocked",
                p.institute.name if p.institute else "Global",
                p.school_class.name if p.school_class else "-",
            ])
    elif report_type == "doubts":
        writer.writerow(["Student", "Chapter", "Mode", "Level", "Resolved", "Question", "AI Summary"])
        for d in DoubtLog.objects.select_related("student", "chapter").all():
            writer.writerow([
                d.student.username if d.student else "Guest",
                f"Ch. {d.chapter.number}: {d.chapter.title}" if d.chapter else "-",
                d.get_input_mode_display(),
                d.get_explanation_level_display(),
                "Yes" if d.is_resolved else "No",
                d.question_text,
                d.ai_summary,
            ])
    elif report_type == "classes":
        writer.writerow(["Title", "Chapter", "Institute", "Teacher", "Duration (min)", "Checkpoints", "Status", "URL"])
        for cls in RecordedClass.objects.select_related("chapter", "institute", "teacher").all():
            writer.writerow([
                cls.title,
                f"Ch. {cls.chapter.number}: {cls.chapter.title}",
                cls.institute.name,
                cls.teacher.username if cls.teacher else "Unassigned",
                cls.duration_minutes,
                cls.checkpoint_count,
                cls.get_status_display(),
                cls.video_url,
            ])
    else:
        writer.writerow(["Student", "Chapter", "Completion (%)", "Videos Watched", "Doubts Asked", "Quiz Score"])
        for prog in StudentProgress.objects.select_related("student", "chapter").all():
            writer.writerow([
                prog.student.username,
                f"Ch. {prog.chapter.number}: {prog.chapter.title}",
                prog.completion_percent,
                prog.videos_watched,
                prog.doubts_asked,
                prog.quiz_score,
            ])
    return response


class InstituteViewSet(viewsets.ModelViewSet):
    """CRUD API for managing Knowvia institutes (admins only)."""

    queryset = Institute.objects.all()
    serializer_class = InstituteSerializer
    permission_classes = [IsKnowviaAdmin]


class SchoolClassViewSet(viewsets.ModelViewSet):
    """CRUD API for academic classes/batches (admins only)."""

    queryset = SchoolClass.objects.select_related("institute", "class_teacher").prefetch_related("subjects").all()
    serializer_class = SchoolClassSerializer
    permission_classes = [IsKnowviaAdmin]


class SubjectViewSet(viewsets.ModelViewSet):
    """Public read, admin write API for academic subjects."""

    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAdminOrReadOnly]


class ChapterViewSet(viewsets.ModelViewSet):
    """Public read, admin write API for syllabus chapters."""

    queryset = Chapter.objects.select_related("subject").prefetch_related("topics").all()
    serializer_class = ChapterSerializer
    permission_classes = [IsAdminOrReadOnly]


class TopicViewSet(viewsets.ModelViewSet):
    """Public read, admin write API for chapter topics and curated notes."""

    queryset = Topic.objects.select_related("chapter").all()
    serializer_class = TopicSerializer
    permission_classes = [IsAdminOrReadOnly]


class RecordedClassViewSet(viewsets.ModelViewSet):
    """CRUD API for video lessons and content publishing status."""

    queryset = RecordedClass.objects.select_related("institute", "chapter", "teacher").all()
    serializer_class = RecordedClassSerializer
    permission_classes = [IsAdminOrReadOnly]


class DoubtLogViewSet(viewsets.ModelViewSet):
    """CRUD API for student doubts across text, voice, photo, and YouTube modes."""

    queryset = DoubtLog.objects.select_related("student", "chapter").all()
    serializer_class = DoubtLogSerializer


class StudentProgressViewSet(viewsets.ModelViewSet):
    """CRUD API for monitoring and updating student chapter progress (admins only)."""

    queryset = StudentProgress.objects.select_related("student", "chapter").all()
    serializer_class = StudentProgressSerializer
    permission_classes = [IsKnowviaAdmin]


class PlatformSettingViewSet(viewsets.ModelViewSet):
    """CRUD API for global Knowvia platform configuration settings (admins only)."""

    queryset = PlatformSetting.objects.all()
    serializer_class = PlatformSettingSerializer
    permission_classes = [IsKnowviaAdmin]
