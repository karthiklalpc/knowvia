"""URL routes for Knowvia authentication and user profile APIs."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .teacher_views import (
    MyTeacherProfileApiView,
    StudentRemarkViewSet,
    TeacherClassAssignmentViewSet,
    TeacherDashboardApiView,
    TeacherProfileViewSet,
    TeacherUploadVideoApiView,
)
from .views import (
    AdminManageUserDetailView,
    AdminManageUserListCreateView,
    ApiLoginView,
    ApiLogoutView,
    AuthConfigApiView,
    CurrentUserView,
    ForgotPasswordApiView,
    GoogleLoginApiView,
    ProfileUpdateApiView,
    RegisterApiView,
    UserDirectoryView,
)

app_name = "accounts"

router = DefaultRouter()
router.register("teacher-profiles", TeacherProfileViewSet, basename="teacher-profile")
router.register("teacher-assignments", TeacherClassAssignmentViewSet, basename="teacher-assignment")
router.register("student-remarks", StudentRemarkViewSet, basename="student-remark")

urlpatterns = [
    path("config/", AuthConfigApiView.as_view(), name="api-auth-config"),
    path("register/", RegisterApiView.as_view(), name="api-register"),
    path("login/", ApiLoginView.as_view(), name="api-login"),
    path("forgot-password/", ForgotPasswordApiView.as_view(), name="api-forgot-password"),
    path("google/", GoogleLoginApiView.as_view(), name="api-google-login"),
    path("logout/", ApiLogoutView.as_view(), name="api-logout"),
    path("me/", CurrentUserView.as_view(), name="api-me"),
    path("profile/", ProfileUpdateApiView.as_view(), name="api-profile"),
    path("users/", UserDirectoryView.as_view(), name="api-users"),
    path("manage-users/", AdminManageUserListCreateView.as_view(), name="api-manage-users"),
    path("manage-users/<int:profile_id>/", AdminManageUserDetailView.as_view(), name="api-manage-user-detail"),
    # Teacher Module APIs
    path("teacher/dashboard/", TeacherDashboardApiView.as_view(), name="api-teacher-dashboard"),
    path("teacher/profile/", MyTeacherProfileApiView.as_view(), name="api-teacher-profile"),
    path("teacher/upload-video/", TeacherUploadVideoApiView.as_view(), name="api-teacher-upload-video"),
    path("", include(router.urls)),
]
