from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from . import views

urlpatterns = [
    path("auth/login/", obtain_auth_token, name="api_login"),
    path("auth/activate/", views.ActivateAccountView.as_view(), name="api_activate"),
    path("auth/me/", views.current_user_view, name="api_me"),

    # Lecturer side
    path("sessions/create/", views.CreateSessionView.as_view(), name="session-create"),
    path("sessions/<int:session_id>/qr/", views.SessionQRView.as_view(), name="session-qr"),
    path("sessions/<int:session_id>/generate-signout-code/",
         views.GenerateSignOutCodeView.as_view(), name="session-signout-code"),
    path("sessions/<int:session_id>/live-attendance/",
         views.LiveAttendanceView.as_view(), name="session-live-attendance"),
    path("sessions/<int:session_id>/export/",
         views.ExportSessionReportView.as_view(), name="session-export"),
    path("sessions/<int:session_id>/end/", views.EndSessionView.as_view(), name="session-end"),
    path("attendance/<int:record_id>/", views.EditAttendanceRecordView.as_view(), name="attendance-edit"),

    # Roster import
    path("courses/<int:course_id>/roster-import/",
         views.RosterImportView.as_view(), name="course-roster-import"),

    # Student side
    path("attendance/sign-in/", views.SignInView.as_view(), name="attendance-sign-in"),
    path("attendance/sign-out/", views.SignOutView.as_view(), name="attendance-sign-out"),
    path("students/<int:student_id>/history/", views.StudentHistoryView.as_view(), name="student-history"),
    path("students/active-sessions/", views.active_sessions_for_student, name="active-sessions"),
]
