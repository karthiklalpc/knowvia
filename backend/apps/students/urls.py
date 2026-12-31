"""URL routes for Knowvia 2. Student Module REST APIs."""

from django.urls import path
from .views import (
    StudentAskQuestionApiView,
    StudentChapterProgressApiView,
    StudentDashboardApiView,
    StudentLogVideoApiView,
    StudentProfileApiView,
    StudentSubjectToggleApiView,
    StudentSubmitQuizApiView,
)

app_name = "students"

urlpatterns = [
    path("dashboard/", StudentDashboardApiView.as_view(), name="student-dashboard"),
    path("profile/", StudentProfileApiView.as_view(), name="student-profile"),
    path("subjects/toggle/", StudentSubjectToggleApiView.as_view(), name="student-subject-toggle"),
    path("ask/", StudentAskQuestionApiView.as_view(), name="student-ask"),
    path("progress/", StudentChapterProgressApiView.as_view(), name="student-progress"),
    path("quizzes/<int:quiz_id>/submit/", StudentSubmitQuizApiView.as_view(), name="student-quiz-submit"),
    path("history/video/", StudentLogVideoApiView.as_view(), name="student-log-video"),
]
