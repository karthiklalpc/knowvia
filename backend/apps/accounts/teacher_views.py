"""REST API views for Knowvia's Teacher Module: profile, class assignments, and student remarks."""

from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.learning.models import Chapter, DoubtLog, Institute, RecordedClass, SchoolClass, StudentProgress, Subject
from apps.learning.serializers import (
    ChapterSerializer,
    DoubtLogSerializer,
    InstituteSerializer,
    RecordedClassSerializer,
    SchoolClassSerializer,
    StudentProgressSerializer,
    SubjectSerializer,
)
from .models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile
from .permissions import IsKnowviaAdmin, IsTeacherOrAdmin
from .serializers import (
    StudentRemarkSerializer,
    TeacherClassAssignmentSerializer,
    TeacherProfileSerializer,
    UserProfileSerializer,
    get_or_create_teacher_profile,
    get_or_create_user_profile,
)


class TeacherDashboardApiView(APIView):
    """Returns full Teacher Dashboard payload: profile, assignments, remarks, videos, students, and progress."""

    permission_classes = [IsTeacherOrAdmin]

    def get(self, request):
        """Aggregate all Teacher Module data scoped to the authenticated teacher."""
        tp = get_or_create_teacher_profile(request.user)
        assignments = (
            TeacherClassAssignment.objects.select_related("teacher", "school_class", "subject")
            .filter(teacher=tp)
        )
        remarks = (
            StudentRemark.objects.select_related("teacher", "student__user")
            .filter(teacher=tp)
        )
        my_videos = RecordedClass.objects.select_related("institute", "chapter", "teacher").filter(
            teacher=request.user
        )
        students = UserProfile.objects.select_related("user", "school_class", "institute").filter(
            role=UserProfile.Role.STUDENT
        )
        assigned_class_ids = list(assignments.values_list("school_class_id", flat=True))
        student_user_ids = [s.user_id for s in students]
        progress_records = StudentProgress.objects.select_related("student", "chapter").filter(
            student_id__in=student_user_ids
        )
        doubts = DoubtLog.objects.select_related("student", "chapter").all()[:15]

        return Response(
            {
                "kpis": {
                    "assigned_classes": len(set(assigned_class_ids)),
                    "assigned_subjects": assignments.values("subject_id").distinct().count(),
                    "videos_uploaded": my_videos.count(),
                    "published_videos": my_videos.filter(status=RecordedClass.Status.PUBLISHED).count(),
                    "remarks_written": remarks.count(),
                    "total_students": students.count(),
                },
                "teacher_profile": TeacherProfileSerializer(tp).data,
                "assignments": TeacherClassAssignmentSerializer(assignments, many=True).data,
                "remarks": StudentRemarkSerializer(remarks, many=True).data,
                "videos": RecordedClassSerializer(my_videos, many=True).data,
                "students": UserProfileSerializer(students, many=True).data,
                "progress_records": StudentProgressSerializer(progress_records, many=True).data,
                "recent_doubts": DoubtLogSerializer(doubts, many=True).data,
                "chapters": ChapterSerializer(Chapter.objects.select_related("subject").all(), many=True).data,
                "subjects": SubjectSerializer(Subject.objects.all(), many=True).data,
                "school_classes": SchoolClassSerializer(SchoolClass.objects.all(), many=True).data,
                "institutes": InstituteSerializer(Institute.objects.all(), many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class MyTeacherProfileApiView(APIView):
    """Allows a Teacher to view and update their own TeacherProfile fields."""

    permission_classes = [IsTeacherOrAdmin]

    def get(self, request):
        """Return the signed-in teacher's TeacherProfile record."""
        tp = get_or_create_teacher_profile(request.user)
        return Response(TeacherProfileSerializer(tp).data, status=status.HTTP_200_OK)

    def patch(self, request):
        """Update mobile, full_name, qualification, specialization, experience_years, or profile_photo."""
        tp = get_or_create_teacher_profile(request.user)
        serializer = TeacherProfileSerializer(tp, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        # Keep Django User full name and UserProfile.phone_number in sync.
        if "full_name" in request.data:
            parts = (tp.full_name or "").strip().split(None, 1)
            request.user.first_name = parts[0] if parts else ""
            request.user.last_name = parts[1] if len(parts) > 1 else ""
            request.user.save(update_fields=["first_name", "last_name"])
        if "mobile" in request.data:
            up = get_or_create_user_profile(request.user)
            up.phone_number = tp.mobile
            up.save(update_fields=["phone_number"])
        return Response(serializer.data, status=status.HTTP_200_OK)


class TeacherUploadVideoApiView(APIView):
    """Allows a Teacher to submit a new recorded class video for review/publishing."""

    permission_classes = [IsTeacherOrAdmin]

    def post(self, request):
        """Create a RecordedClass owned by the signed-in teacher in Pending Review status."""
        chapter = get_object_or_404(Chapter, pk=request.data.get("chapter"))
        institute = (
            Institute.objects.filter(pk=request.data.get("institute")).first()
            or get_or_create_user_profile(request.user).institute
            or Institute.objects.first()
        )
        title = (request.data.get("title") or "").strip()
        if not title:
            return Response({"detail": "Video title is required."}, status=status.HTTP_400_BAD_REQUEST)
        if not institute:
            return Response({"detail": "No active institute found."}, status=status.HTTP_400_BAD_REQUEST)

        cls = RecordedClass.objects.create(
            institute=institute,
            chapter=chapter,
            teacher=request.user,
            title=title,
            description=(request.data.get("description") or "").strip(),
            video_url=(request.data.get("video_url") or "").strip(),
            duration_minutes=int(request.data.get("duration_minutes") or 25),
            checkpoint_count=int(request.data.get("checkpoint_count") or 0),
            status=RecordedClass.Status.PENDING,
        )
        return Response(RecordedClassSerializer(cls).data, status=status.HTTP_201_CREATED)


class TeacherProfileViewSet(viewsets.ModelViewSet):
    """Admin CRUD API for listing and updating all TeacherProfile records."""

    queryset = TeacherProfile.objects.select_related("user").all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsKnowviaAdmin]


class TeacherClassAssignmentViewSet(viewsets.ModelViewSet):
    """API for assigning Classes and Subjects to Teachers (admins write, teachers read own)."""

    queryset = TeacherClassAssignment.objects.select_related("teacher", "school_class", "subject").all()
    serializer_class = TeacherClassAssignmentSerializer
    permission_classes = [IsTeacherOrAdmin]

    def get_queryset(self):
        """Return all assignments for admins, or only the caller's own assignments for teachers."""
        qs = super().get_queryset()
        profile = get_or_create_user_profile(self.request.user)
        if profile.is_admin_role():
            return qs
        return qs.filter(teacher__user=self.request.user)


class StudentRemarkViewSet(viewsets.ModelViewSet):
    """CRUD API for Teacher feedback remarks about Students."""

    queryset = StudentRemark.objects.select_related("teacher", "student__user").all()
    serializer_class = StudentRemarkSerializer
    permission_classes = [IsTeacherOrAdmin]

    def get_queryset(self):
        """Admins see all remarks; teachers see remarks they created."""
        qs = super().get_queryset()
        profile = get_or_create_user_profile(self.request.user)
        if profile.is_admin_role():
            return qs
        return qs.filter(teacher__user=self.request.user)

    def create(self, request, *args, **kwargs):
        """Automatically attach the signed-in teacher when teacher is omitted."""
        data = request.data.copy()
        if not data.get("teacher"):
            tp = get_or_create_teacher_profile(request.user)
            data["teacher"] = tp.teacher_id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
