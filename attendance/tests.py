from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from io import BytesIO
from rest_framework.test import APIClient
from .models import User, Course, Enrollment, Session, SignInQRCode, SignOutCode, AttendanceRecord
from .roster_import import process_roster_row, split_full_name


class FullAttendanceWorkflowTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.lecturer = User.objects.create_user(
            username="dr_okafor", password="pass1234", role="lecturer",
            first_name="Dr.", last_name="Okafor", department="CS",
        )
        self.student_ontime = User.objects.create_user(
            username="franklin", password="pass1234", role="student",
            first_name="Franklin", last_name="Eze",
            matric_number="2020/123456", department="CS",
        )
        self.student_late = User.objects.create_user(
            username="chidi", password="pass1234", role="student",
            first_name="Chidi", last_name="Nwosu",
            matric_number="2020/654321", department="CS",
        )
        self.course = Course.objects.create(code="CSC301", title="Data Structures", department="CS")
        Enrollment.objects.create(student=self.student_ontime, course=self.course)
        Enrollment.objects.create(student=self.student_late, course=self.course)

        # Lecturer creates a session: 60 min total, on-time cutoff = 20 min
        self.session = Session.objects.create(
            course=self.course, lecturer=self.lecturer,
            start_time=timezone.now(), total_duration_minutes=60, ontime_cutoff_minutes=20,
        )
        self.qr = SignInQRCode.objects.create(session=self.session)

    def test_ontime_signin_marks_present(self):
        self.client.force_authenticate(user=self.student_ontime)
        response = self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["sign_in_status"], "ontime")
        self.assertEqual(response.data["final_status"], "present")

    def test_late_signin_marks_late(self):
        # Simulate signing in 25 minutes after start (cutoff is 20 min)
        self.session.start_time = timezone.now() - timedelta(minutes=25)
        self.session.save()
        self.client.force_authenticate(user=self.student_late)
        response = self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["sign_in_status"], "late")
        self.assertEqual(response.data["final_status"], "late")

    def test_expired_qr_after_session_ends_is_rejected(self):
        self.session.start_time = timezone.now() - timedelta(minutes=90)  # session ended 30 min ago
        self.session.save()
        self.client.force_authenticate(user=self.student_ontime)
        response = self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        self.assertEqual(response.status_code, 400)

    def test_duplicate_signin_rejected(self):
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        response = self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        self.assertEqual(response.status_code, 400)
        self.assertIn("already signed in", response.data["detail"])

    def test_full_signin_signout_flow(self):
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})

        # Lecturer generates sign-out code
        self.client.force_authenticate(user=self.lecturer)
        signout_response = self.client.post(
            f"/api/sessions/{self.session.id}/generate-signout-code/", {"expires_in_seconds": 45}
        )
        self.assertEqual(signout_response.status_code, 201)
        code = signout_response.data["code_value"]

        # Student signs out with that code
        self.client.force_authenticate(user=self.student_ontime)
        response = self.client.post("/api/attendance/sign-out/", {"code_value": code})
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["signed_out_at"])
        self.assertEqual(response.data["final_status"], "present")

    def test_expired_signout_code_rejected(self):
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})

        signout_code = SignOutCode.objects.create(
            session=self.session, expires_at=timezone.now() - timedelta(seconds=1)
        )
        response = self.client.post("/api/attendance/sign-out/", {"code_value": signout_code.code_value})
        self.assertEqual(response.status_code, 400)

    def test_missed_signout_leaves_no_signout_timestamp(self):
        # Student signs in but never signs out - final_status should NOT silently become "present" forever untouched
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        record = AttendanceRecord.objects.get(student=self.student_ontime, session=self.session)
        self.assertIsNone(record.signed_out_at)

    def test_end_session_marks_unrecorded_students_absent(self):
        # student_late never signs in at all
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})

        self.client.force_authenticate(user=self.lecturer)
        response = self.client.post(f"/api/sessions/{self.session.id}/end/")
        self.assertEqual(response.status_code, 200)

        absent_record = AttendanceRecord.objects.get(student=self.student_late, session=self.session)
        self.assertEqual(absent_record.final_status, "absent")

    def test_audit_log_created_on_lecturer_edit(self):
        self.client.force_authenticate(user=self.student_ontime)
        self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        record = AttendanceRecord.objects.get(student=self.student_ontime, session=self.session)

        self.client.force_authenticate(user=self.lecturer)
        response = self.client.patch(f"/api/attendance/{record.id}/", {"final_status": "absent"})
        self.assertEqual(response.status_code, 200)

        record.refresh_from_db()
        self.assertEqual(record.final_status, "absent")
        audit_entries = record.audit_logs.all()
        self.assertEqual(audit_entries.count(), 1)
        self.assertEqual(audit_entries[0].old_value, "present")
        self.assertEqual(audit_entries[0].new_value, "absent")
        self.assertEqual(audit_entries[0].edited_by, self.lecturer)

    def test_student_cannot_create_session(self):
        self.client.force_authenticate(user=self.student_ontime)
        response = self.client.post("/api/sessions/create/", {
            "course": self.course.id, "total_duration_minutes": 60, "ontime_cutoff_minutes": 20,
        })
        self.assertEqual(response.status_code, 403)

    def test_non_enrolled_student_cannot_sign_in(self):
        outsider = User.objects.create_user(
            username="outsider", password="pass1234", role="student", matric_number="2020/999999"
        )
        self.client.force_authenticate(user=outsider)
        response = self.client.post("/api/attendance/sign-in/", {"code_value": self.qr.code_value})
        self.assertEqual(response.status_code, 403)


class AccountActivationTest(TestCase):
    ACTIVATION_LOOKUP_ERROR = (
        "Unable to activate account. Check your matric number and email, "
        "or contact your department administrator."
    )

    def setUp(self):
        self.client = APIClient()

    def test_student_activation_success_with_email(self):
        user = User.objects.create(
            username="2020/222333",
            role="student",
            first_name="Ada",
            last_name="Nwankwo",
            matric_number="2020/222333",
            email="ada@example.com",
            department="CS",
            level="300L",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()

        response = self.client.post(
            "/api/auth/activate/",
            {
                "identifier": "2020/222333",
                "email": "ada@example.com",
                "password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_activated)
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_student_activation_without_email_on_file(self):
        user = User.objects.create(
            username="2020/222334",
            role="student",
            matric_number="2020/222334",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()

        response = self.client.post(
            "/api/auth/activate/",
            {"identifier": "2020/222334", "email": "", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_activated)

    def test_activation_unknown_identifier_returns_generic_error(self):
        response = self.client.post(
            "/api/auth/activate/",
            {"identifier": "UNKNOWN-ID", "email": "x@example.com", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], self.ACTIVATION_LOOKUP_ERROR)

    def test_activation_email_mismatch_returns_generic_error(self):
        user = User.objects.create(
            username="2021/200001",
            role="student",
            matric_number="2021/200001",
            email="student@example.com",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()

        response = self.client.post(
            "/api/auth/activate/",
            {
                "identifier": "2021/200001",
                "email": "wrong@example.com",
                "password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], self.ACTIVATION_LOOKUP_ERROR)

    def test_activation_already_activated_returns_400(self):
        User.objects.create_user(
            username="2020/333444",
            password="StrongPass123!",
            role="student",
            matric_number="2020/333444",
            email="student@example.com",
            is_activated=True,
        )

        response = self.client.post(
            "/api/auth/activate/",
            {
                "identifier": "2020/333444",
                "email": "student@example.com",
                "password": "AnotherStrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["detail"], "Account already activated.")

    def test_non_activated_account_cannot_login(self):
        user = User.objects.create(
            username="2020/444555",
            role="student",
            matric_number="2020/444555",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()

        response = self.client.post(
            "/api/auth/login/",
            {"username": "2020/444555", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_activation_by_staff_id_also_works(self):
        lecturer = User.objects.create(
            username="cs-staff-014",
            role="lecturer",
            first_name="Ngozi",
            last_name="Okoye",
            staff_id="CS-STAFF-014",
            department="CS",
            is_activated=False,
        )
        lecturer.set_unusable_password()
        lecturer.save()

        response = self.client.post(
            "/api/auth/activate/",
            {"identifier": "CS-STAFF-014", "email": "", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        lecturer.refresh_from_db()
        self.assertTrue(lecturer.is_activated)
        self.assertTrue(lecturer.check_password("StrongPass123!"))


class RosterImportTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.lecturer = User.objects.create_user(
            username="dr_roster", password="pass1234", role="lecturer",
            first_name="Dr.", last_name="Roster", department="CS",
        )
        self.course = Course.objects.create(code="CSC301", title="Data Structures", department="CS")

    def test_split_full_name(self):
        self.assertEqual(split_full_name("Ada Nwankwo"), ("Ada", "Nwankwo"))
        self.assertEqual(split_full_name("Madonna"), ("Madonna", ""))
        self.assertEqual(split_full_name(""), ("", ""))

    def test_process_roster_row_creates_user_and_enrollment(self):
        row = {
            "matric_number": "2021/100001",
            "full_name": "Ada Nwankwo",
            "email": "ada@example.com",
            "level": "300L",
        }
        result = process_roster_row(row, self.course, row_number=2)
        self.assertEqual(result["status"], "created")
        user = User.objects.get(matric_number="2021/100001")
        self.assertFalse(user.is_activated)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(Enrollment.objects.filter(student=user, course=self.course).exists())

    def test_process_roster_row_enrolls_existing_user(self):
        user = User.objects.create(
            username="2021/100002",
            role="student",
            matric_number="2021/100002",
            first_name="Chidi",
            last_name="Okoro",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()

        result = process_roster_row(
            {
                "matric_number": "2021/100002",
                "full_name": "Chidi Okoro",
                "email": "",
                "level": "300L",
            },
            self.course,
            row_number=2,
        )
        self.assertEqual(result["status"], "enrolled_existing")

    def test_process_roster_row_already_enrolled(self):
        user = User.objects.create(
            username="2021/100003",
            role="student",
            matric_number="2021/100003",
            is_activated=False,
        )
        user.set_unusable_password()
        user.save()
        Enrollment.objects.create(student=user, course=self.course)

        result = process_roster_row(
            {
                "matric_number": "2021/100003",
                "full_name": "Amaka Eze",
                "email": "",
                "level": "300L",
            },
            self.course,
            row_number=2,
        )
        self.assertEqual(result["status"], "already_enrolled")

    def test_roster_import_endpoint(self):
        csv_content = (
            "matric_number,full_name,email,level\n"
            "2021/100010,Tunde Adebayo,tunde@example.com,300L\n"
            "2021/100011,Zainab Bello,,300L\n"
        ).encode("utf-8")
        upload = BytesIO(csv_content)
        upload.name = "roster.csv"

        self.client.force_authenticate(user=self.lecturer)
        response = self.client.post(
            f"/api/courses/{self.course.id}/roster-import/",
            {"file": upload},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_rows"], 2)
        self.assertEqual(response.data["created"], 2)
        self.assertEqual(User.objects.filter(matric_number="2021/100010").count(), 1)

    def test_student_cannot_import_roster(self):
        student = User.objects.create_user(
            username="student1", password="pass1234", role="student", matric_number="2021/100099"
        )
        upload = BytesIO(b"matric_number,full_name,email,level\n2021/100012,Test User,,300L\n")
        upload.name = "roster.csv"

        self.client.force_authenticate(user=student)
        response = self.client.post(
            f"/api/courses/{self.course.id}/roster-import/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 403)


class RemovedStudentActivateEndpointTest(TestCase):
    def test_students_activate_route_removed(self):
        response = APIClient().post("/api/students/activate/", {}, format="json")
        self.assertEqual(response.status_code, 404)
