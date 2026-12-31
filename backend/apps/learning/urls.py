"""URL routing for Knowvia learning and admin CRUD REST APIs."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminReportsApiView,
    ChapterViewSet,
    DashboardSummaryView,
    DoubtLogViewSet,
    InstituteViewSet,
    MemberDashboardView,
    PlatformSettingViewSet,
    PublicPlatformOverviewView,
    RecordedClassViewSet,
    SchoolClassViewSet,
    StudentProgressViewSet,
    SubjectViewSet,
    TopicViewSet,
)

app_name = "learning"

router = DefaultRouter()
router.register("institutes", InstituteViewSet, basename="institute")
router.register("school-classes", SchoolClassViewSet, basename="school-class")
router.register("subjects", SubjectViewSet, basename="subject")
router.register("chapters", ChapterViewSet, basename="chapter")
router.register("topics", TopicViewSet, basename="topic")
router.register("classes", RecordedClassViewSet, basename="recorded-class")
router.register("doubts", DoubtLogViewSet, basename="doubt")
router.register("progress", StudentProgressViewSet, basename="progress")
router.register("settings", PlatformSettingViewSet, basename="setting")

urlpatterns = [
    path("overview/", PublicPlatformOverviewView.as_view(), name="public-overview"),
    path("member-dashboard/", MemberDashboardView.as_view(), name="member-dashboard"),
    path("dashboard/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("reports/", AdminReportsApiView.as_view(), name="admin-reports"),
    path("", include(router.urls)),
]
