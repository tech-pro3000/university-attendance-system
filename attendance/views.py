import csv
from io import TextIOWrapper

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    User, Course, Enrollment, Session, SignInQRCode, SignOutCode,
    AttendanceRecord, AuditLog,
)
from .roster_import import process_roster_row
from .serializers import (
    SessionSerializer, SignInQRCodeSerializer, SignOutCodeSerializer,
    AttendanceRecordSerializer, UserSerializer, RosterImportSerializer,
    AccountActivationSerializer,
)

ACTIVATION_LOOKUP_ERROR = (
    "Unable to activate account. Check your matric number and email, "
    "or contact your department administrator."
)
ROSTER_REQUIRED_COLUMNS = ["matric_number", "full_name", "email", "level"]


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def current_user_view(request):
    """GET /api/auth/me/ - returns the logged-in user's profile, used by the frontend after login."""
    return Response(UserSerializer(request.user).data)


class ActivateAccountView(APIView):
    """
    POST /api/auth/activate/ - single activation flow for pre-loaded students and lecturers.

    Students verify matric number + email (from roster import). Lecturers verify staff ID + email
    when an email is on file; leave email blank if none was provided at import time.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = AccountActivationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        identifier = serializer.validated_data["identifier"].strip()
        email = (serializer.validated_data.get("email") or "").strip()
        password = serializer.validated_data["password"]

        try:
            user = User.objects.get(Q(matric_number=identifier) | Q(staff_id=identifier))
        except User.DoesNotExist:
            return Response({"detail": ACTIVATION_LOOKUP_ERROR}, status=status.HTTP_404_NOT_FOUND)
        except User.MultipleObjectsReturned:
            return Response(
                {"detail": "Multiple accounts found for this ID. Contact support."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_activated:
            return Response(
                {"detail": "Account already activated."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stored_email = (user.email or "").strip().lower()
        if stored_email != email.lower():
            return Response({"detail": ACTIVATION_LOOKUP_ERROR}, status=status.HTTP_404_NOT_FOUND)

        try:
            validate_password(password, user=user)
        except ValidationError as exc:
            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        if not user.username:
            user.username = identifier.lower()
        user.set_password(password)
        user.is_activated = True
        user.save()
        return Response({"detail": "Account activated successfully. You can now log in."})


class IsLecturer(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.LECTURER


class IsStudent(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.STUDENT


class RosterImportView(APIView):
    """POST /api/courses/<course_id>/roster-import/ - bulk enroll students from CSV."""
    permission_classes = [IsLecturer]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, course_id):
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = RosterImportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        csv_file = serializer.validated_data["file"]
        decoded_file = TextIOWrapper(csv_file.file, encoding="utf-8-sig")
        reader = csv.DictReader(decoded_file)

        missing_headers = [
            column for column in ROSTER_REQUIRED_COLUMNS
            if column not in (reader.fieldnames or [])
        ]
        if missing_headers:
            return Response(
                {"detail": f"Missing required CSV column(s): {', '.join(missing_headers)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        summary = {
            "total_rows": 0,
            "created": 0,
            "enrolled_existing": 0,
            "already_enrolled": 0,
            "errors": [],
        }

        for row_number, row in enumerate(reader, start=2):
            summary["total_rows"] += 1
            result = process_roster_row(row, course, row_number)
            status_key = result["status"]

            if status_key == "created":
                summary["created"] += 1
            elif status_key == "enrolled_existing":
                summary["enrolled_existing"] += 1
            elif status_key == "already_enrolled":
                summary["already_enrolled"] += 1
            elif status_key == "error":
                summary["errors"].append({
                    "row": result["row"],
                    "matric_number": result["matric_number"],
                    "reason": result["reason"],
                })

        return Response(summary, status=status.HTTP_200_OK)


# ---------- LECTURER SIDE ----------

class CreateSessionView(generics.CreateAPIView):
    """POST /api/sessions/create - lecturer sets course, duration, on-time cutoff."""
    serializer_class = SessionSerializer
    permission_classes = [IsLecturer]

    def perform_create(self, serializer):
        session = serializer.save(lecturer=self.request.user)
        # Auto-generate the static sign-in QR code for this session
        SignInQRCode.objects.create(session=session)


class SessionQRView(APIView):
    """GET /api/sessions/:id/qr - lecturer fetches the sign-in QR code value to display."""
    permission_classes = [IsLecturer]

    def get(self, request, session_id):
        try:
            qr = SignInQRCode.objects.get(session_id=session_id, session__lecturer=request.user)
        except SignInQRCode.DoesNotExist:
            return Response({"detail": "QR code not found."}, status=404)
        return Response(SignInQRCodeSerializer(qr).data)


class GenerateSignOutCodeView(APIView):
    """POST /api/sessions/:id/generate-signout-code - lecturer triggers sign-out window."""
    permission_classes = [IsLecturer]

    def post(self, request, session_id):
        try:
            session = Session.objects.get(id=session_id, lecturer=request.user)
        except Session.DoesNotExist:
            return Response({"detail": "Session not found."}, status=404)

        expiry_seconds = int(request.data.get("expires_in_seconds", 45))
        code = SignOutCode.objects.create(
            session=session,
            expires_at=timezone.now() + timezone.timedelta(seconds=expiry_seconds),
        )
        return Response(SignOutCodeSerializer(code).data, status=201)


class LiveAttendanceView(APIView):
    """GET /api/sessions/:id/live-attendance - live list + counts for the lecturer dashboard."""
    permission_classes = [IsLecturer]

    def get(self, request, session_id):
        try:
            session = Session.objects.get(id=session_id, lecturer=request.user)
        except Session.DoesNotExist:
            return Response({"detail": "Session not found."}, status=404)

        records = AttendanceRecord.objects.filter(session=session)
        data = AttendanceRecordSerializer(records, many=True).data
        counts = {
            "present": records.filter(final_status="present").count(),
            "late": records.filter(final_status="late").count(),
            "left_early": records.filter(final_status="left_early").count(),
            "absent": records.filter(final_status="absent").count(),
            "total_enrolled": Enrollment.objects.filter(course=session.course).count(),
        }
        return Response({"session": SessionSerializer(session).data, "counts": counts, "records": data})


class ExportSessionReportView(APIView):
    """GET /api/sessions/:id/export - download attendance as CSV."""
    permission_classes = [IsLecturer]

    def get(self, request, session_id):
        try:
            session = Session.objects.get(id=session_id, lecturer=request.user)
        except Session.DoesNotExist:
            return Response({"detail": "Session not found."}, status=404)

        response = HttpResponse(content_type="text/csv")
        filename = f"{session.course.code}_{session.date}_attendance.csv"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow(["Matric Number", "Student Name", "Signed In At", "Sign-in Status",
                          "Signed Out At", "Final Status"])
        for record in AttendanceRecord.objects.filter(session=session).select_related("student"):
            writer.writerow([
                record.student.matric_number, record.student.get_full_name(),
                record.signed_in_at, record.sign_in_status,
                record.signed_out_at, record.final_status,
            ])
        return response


class EditAttendanceRecordView(APIView):
    """PATCH /api/attendance/:record_id - lecturer edits a record; every change is logged."""
    permission_classes = [IsLecturer]

    def patch(self, request, record_id):
        try:
            record = AttendanceRecord.objects.get(id=record_id, session__lecturer=request.user)
        except AttendanceRecord.DoesNotExist:
            return Response({"detail": "Record not found."}, status=404)

        editable_fields = ["final_status", "sign_in_status"]
        for field in editable_fields:
            if field in request.data:
                old_value = getattr(record, field)
                new_value = request.data[field]
                if str(old_value) != str(new_value):
                    setattr(record, field, new_value)
                    AuditLog.objects.create(
                        record=record, edited_by=request.user, field_changed=field,
                        old_value=str(old_value), new_value=str(new_value),
                    )
        record.save()
        return Response(AttendanceRecordSerializer(record).data)


class EndSessionView(APIView):
    """POST /api/sessions/:id/end"""
    permission_classes = [IsLecturer]

    def post(self, request, session_id):
        try:
            session = Session.objects.get(id=session_id, lecturer=request.user)
        except Session.DoesNotExist:
            return Response({"detail": "Session not found."}, status=404)
        session.status = Session.Status.ENDED
        session.save()

        # Anyone still enrolled with no attendance record at all becomes explicitly Absent
        enrolled_students = Enrollment.objects.filter(course=session.course).values_list("student_id", flat=True)
        existing = set(AttendanceRecord.objects.filter(session=session).values_list("student_id", flat=True))
        for student_id in enrolled_students:
            if student_id not in existing:
                AttendanceRecord.objects.create(
                    student_id=student_id, session=session,
                    final_status=AttendanceRecord.FinalStatus.ABSENT,
                )
        return Response(SessionSerializer(session).data)


# ---------- STUDENT SIDE ----------

class SignInView(APIView):
    """POST /api/attendance/sign-in - student submits matric_number + scanned QR value."""
    permission_classes = [IsStudent]

    def post(self, request):
        code_value = request.data.get("code_value")
        try:
            qr = SignInQRCode.objects.get(code_value=code_value)
        except SignInQRCode.DoesNotExist:
            return Response({"detail": "Invalid QR code."}, status=400)

        session = qr.session
        if not qr.is_valid():
            return Response({"detail": "This QR code has expired or the session has ended."}, status=400)

        if not Enrollment.objects.filter(student=request.user, course=session.course).exists():
            return Response({"detail": "You are not enrolled in this course."}, status=403)

        record, created = AttendanceRecord.objects.get_or_create(
            student=request.user, session=session,
        )
        if record.signed_in_at:
            return Response({"detail": "You have already signed in for this session."}, status=400)

        now = timezone.now()
        record.signed_in_at = now
        if now <= session.ontime_deadline:
            record.sign_in_status = AttendanceRecord.SignInStatus.ONTIME
            record.final_status = AttendanceRecord.FinalStatus.PRESENT
        else:
            record.sign_in_status = AttendanceRecord.SignInStatus.LATE
            record.final_status = AttendanceRecord.FinalStatus.LATE
        record.save()
        return Response(AttendanceRecordSerializer(record).data, status=201)


class SignOutView(APIView):
    """POST /api/attendance/sign-out - student submits matric_number + sign-out code."""
    permission_classes = [IsStudent]

    def post(self, request):
        code_value = request.data.get("code_value")
        try:
            signout_code = SignOutCode.objects.filter(code_value=code_value).latest("issued_at")
        except SignOutCode.DoesNotExist:
            return Response({"detail": "Invalid sign-out code."}, status=400)

        if not signout_code.is_valid():
            return Response({"detail": "This sign-out code has expired."}, status=400)

        session = signout_code.session
        try:
            record = AttendanceRecord.objects.get(student=request.user, session=session)
        except AttendanceRecord.DoesNotExist:
            return Response({"detail": "You did not sign in for this session."}, status=400)

        if not record.signed_in_at:
            return Response({"detail": "You did not sign in for this session."}, status=400)

        record.signed_out_at = timezone.now()
        # Preserve whether they were on-time or late, just confirm they stayed
        if record.sign_in_status == AttendanceRecord.SignInStatus.LATE:
            record.final_status = AttendanceRecord.FinalStatus.LATE
        else:
            record.final_status = AttendanceRecord.FinalStatus.PRESENT
        record.save()
        return Response(AttendanceRecordSerializer(record).data)


class StudentHistoryView(APIView):
    """GET /api/students/:id/history - attendance % per course."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, student_id):
        if request.user.role == User.Role.STUDENT and str(request.user.id) != str(student_id):
            return Response({"detail": "Not allowed."}, status=403)

        enrollments = Enrollment.objects.filter(student_id=student_id).select_related("course")
        history = []
        for enrollment in enrollments:
            records = AttendanceRecord.objects.filter(student_id=student_id, session__course=enrollment.course)
            total = records.count()
            present_count = records.filter(final_status__in=["present", "late"]).count()
            percentage = round((present_count / total) * 100, 1) if total else 0
            history.append({
                "course_code": enrollment.course.code,
                "course_title": enrollment.course.title,
                "sessions_recorded": total,
                "present_count": present_count,
                "attendance_percentage": percentage,
            })
        return Response(history)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def active_sessions_for_student(request):
    """GET /api/students/active-sessions - sessions currently open for the logged-in student's courses."""
    course_ids = Enrollment.objects.filter(student=request.user).values_list("course_id", flat=True)
    sessions = Session.objects.filter(course_id__in=course_ids, status=Session.Status.ACTIVE)
    sessions = [s for s in sessions if s.end_time >= timezone.now()]
    return Response(SessionSerializer(sessions, many=True).data)
