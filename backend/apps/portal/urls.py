"""URL routes for the Knowvia Home page, Unified Auth, Member Portal, and Admin Suite."""

from django.urls import path
from . import admin_actions, student_views, teacher_views, views

app_name = "portal"

urlpatterns = [
    path("", views.home_view, name="home"),
    # Unified login & registration routes for everyone (Students, Teachers, Parents, Admins)
    path("login/", views.admin_login_view, name="login"),
    path("join/", views.join_knowvia_view, name="join"),
    path("portal/", student_views.student_portal_view, name="member-dashboard"),
    path("portal/ask-doubt/", student_views.student_ask_web_view, name="ask-doubt"),
    path("portal/subjects/<int:subject_id>/toggle/", student_views.student_toggle_subject_web_view, name="student-toggle-subject"),
    path("portal/chapters/<int:chapter_id>/progress/", student_views.student_update_progress_web_view, name="student-update-progress"),
    path("portal/quizzes/<int:quiz_id>/submit/", student_views.student_submit_quiz_web_view, name="student-submit-quiz"),
    path("portal/videos/<int:video_id>/watch/", student_views.student_log_video_web_view, name="student-log-video"),
    path("portal/profile/update/", student_views.student_update_profile_web_view, name="student-update-profile"),
    # Dedicated Teacher Module Workspace
    path("teacher/", teacher_views.teacher_dashboard_view, name="teacher-dashboard"),
    path("teacher/profile/update/", teacher_views.teacher_update_profile_view, name="teacher-update-profile"),
    path("teacher/remarks/save/", teacher_views.teacher_save_remark_view, name="teacher-save-remark"),
    path("teacher/remarks/<int:remark_id>/delete/", teacher_views.teacher_delete_remark_view, name="teacher-delete-remark"),
    path("teacher/videos/upload/", teacher_views.teacher_upload_video_view, name="teacher-upload-video"),
    path("admin-portal/teachers/assign-class/", teacher_views.admin_assign_teacher_class_view, name="admin-assign-teacher-class"),
    path("admin-portal/teachers/assignments/<int:assignment_id>/delete/", teacher_views.admin_delete_teacher_assignment_view, name="admin-delete-teacher-assignment"),
    # Auth helpers
    path("admin-portal/login/", views.admin_login_view, name="admin-login"),
    path("admin-portal/google-login/", views.google_login_web_view, name="google-login"),
    path("admin-portal/forgot-password/", views.forgot_password_view, name="forgot-password"),
    path("admin-portal/reset/<uidb64>/<token>/", views.reset_password_confirm_view, name="reset-password-confirm"),
    path("admin-portal/logout/", views.admin_logout_view, name="admin-logout"),
    # Admin Dashboard & 12 management modules
    path("admin-portal/dashboard/", views.admin_dashboard_view, name="admin-dashboard"),
    path("admin-portal/students/save/", admin_actions.admin_save_member_view, {"target_role": "student"}, name="save-student"),
    path("admin-portal/teachers/save/", admin_actions.admin_save_member_view, {"target_role": "teacher"}, name="save-teacher"),
    path("admin-portal/users/<int:profile_id>/toggle-block/", admin_actions.admin_toggle_user_block_view, name="toggle-user-block"),
    path("admin-portal/users/<int:profile_id>/delete/", admin_actions.admin_delete_user_view, name="delete-user"),
    path("admin-portal/users/<int:profile_id>/role/", admin_actions.admin_update_user_role_view, name="update-user-role"),
    path("admin-portal/school-classes/save/", admin_actions.admin_save_school_class_view, name="save-school-class"),
    path("admin-portal/school-classes/<int:class_id>/delete/", admin_actions.admin_delete_school_class_view, name="delete-school-class"),
    path("admin-portal/subjects/save/", admin_actions.admin_save_subject_view, name="save-subject"),
    path("admin-portal/subjects/<int:subject_id>/delete/", admin_actions.admin_delete_subject_view, name="delete-subject"),
    path("admin-portal/chapters/save/", admin_actions.admin_save_chapter_view, name="save-chapter"),
    path("admin-portal/chapters/<int:chapter_id>/delete/", admin_actions.admin_delete_chapter_view, name="delete-chapter"),
    path("admin-portal/topics/save/", admin_actions.admin_save_topic_view, name="save-topic"),
    path("admin-portal/topics/<int:topic_id>/delete/", admin_actions.admin_delete_topic_view, name="delete-topic"),
    path("admin-portal/classes/add/", views.add_recorded_class_view, name="add-class"),
    path("admin-portal/classes/<int:class_id>/status/", views.update_class_status_view, name="update-class-status"),
    path("admin-portal/classes/<int:class_id>/delete/", admin_actions.admin_delete_video_view, name="delete-video"),
    path("admin-portal/progress/save/", admin_actions.admin_save_progress_view, name="save-progress"),
    path("admin-portal/reports/<str:report_type>/csv/", admin_actions.admin_export_report_view, name="export-report"),
    path("admin-portal/profile/update/", admin_actions.admin_update_profile_view, name="update-profile"),
    path("admin-portal/institutes/add/", views.add_institute_view, name="add-institute"),
    path("admin-portal/institutes/<int:institute_id>/toggle/", views.toggle_institute_view, name="toggle-institute"),
    path("admin-portal/settings/<int:setting_id>/update/", views.update_setting_view, name="update-setting"),
]
