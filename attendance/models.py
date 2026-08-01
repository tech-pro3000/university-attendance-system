import uuid
import random
import string
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    """Custom user model. Role determines whether this is a Lecturer or Student."""

    class Role(models.TextChoices):
        LECTURER = "lecturer", "Lecturer"
        STUDENT = "student", "Student"

    class Level(models.TextChoices):
        LEVEL_100 = "100L", "100L"
        LEVEL_200 = "200L", "200L"
        LEVEL_300 = "300L", "300L"
        LEVEL_400 = "400L", "400L"
        LEVEL_500 = "500L", "500L"

    role = models.CharField(max_length=10, choices=Role.choices)
    matric_number = models.CharField(max_length=20, blank=True, null=True, unique=True)
    staff_id = models.CharField(max_length=20, blank=True, null=True, unique=True)
    level = models.CharField(max_length=4, choices=Level.choices, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True)
    is_activated = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"


class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)  # e.g. CSC301
    title = models.CharField(max_length=200)
    department = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.code} - {self.title}"


class Enrollment(models.Model):
    """Which students are offering which course."""
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={"role": "student"})
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")

    class Meta:
        unique_together = ("student", "course")

    def __str__(self):
        return f"{self.student} -> {self.course}"


class CourseLecturer(models.Model):
    """Which lecturer(s) teach which course. Assigned via Django admin (HOD's job, done manually for MVP)."""
    lecturer = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={"role": "lecturer"})
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lecturers")

    class Meta:
        unique_together = ("lecturer", "course")

    def __str__(self):
        return f"{self.lecturer} teaches {self.course}"


class Session(models.Model):
    """A single class instance for which attendance is taken."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ENDED = "ended", "Ended"

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sessions")
    lecturer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions_taught")
    date = models.DateField(default=timezone.now)
    start_time = models.DateTimeField(default=timezone.now)
    total_duration_minutes = models.PositiveIntegerField(help_text="How long the whole class runs, e.g. 60")
    ontime_cutoff_minutes = models.PositiveIntegerField(
        help_text="Minutes after start_time within which sign-in counts as 'on time'."
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    @property
    def end_time(self):
        return self.start_time + timezone.timedelta(minutes=self.total_duration_minutes)

    @property
    def ontime_deadline(self):
        return self.start_time + timezone.timedelta(minutes=self.ontime_cutoff_minutes)

    def is_within_session(self, moment=None):
        moment = moment or timezone.now()
        return self.start_time <= moment <= self.end_time

    def __str__(self):
        return f"{self.course.code} session on {self.date}"


def generate_code(length=8):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


class SignInQRCode(models.Model):
    """
    One static QR code per session, prepared beforehand, posted at the doorway/board.
    Valid for the entire session (no rotation) - expires only when the session ends.
    """
    session = models.OneToOneField(Session, on_delete=models.CASCADE, related_name="signin_qr")
    code_value = models.CharField(max_length=64, unique=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        return self.session.status == Session.Status.ACTIVE and self.session.is_within_session()

    def __str__(self):
        return f"QR for {self.session}"


class SignOutCode(models.Model):
    """
    Short-lived code the lecturer announces/writes near the end of class.
    Expires fast (30s-1min) to prevent students who already left from signing out remotely.
    """
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="signout_codes")
    code_value = models.CharField(max_length=10, default=generate_code)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timezone.timedelta(seconds=45)
        super().save(*args, **kwargs)

    def is_valid(self):
        return timezone.now() <= self.expires_at

    def __str__(self):
        return f"Sign-out code for {self.session} ({self.code_value})"


class AttendanceRecord(models.Model):
    class SignInStatus(models.TextChoices):
        ONTIME = "ontime", "On time"
        LATE = "late", "Late"

    class FinalStatus(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"
        LEFT_EARLY = "left_early", "Left early"
        ABSENT = "absent", "Absent"

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="attendance_records")
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="attendance_records")
    signed_in_at = models.DateTimeField(null=True, blank=True)
    sign_in_status = models.CharField(max_length=10, choices=SignInStatus.choices, null=True, blank=True)
    signed_out_at = models.DateTimeField(null=True, blank=True)
    final_status = models.CharField(max_length=12, choices=FinalStatus.choices, default=FinalStatus.ABSENT)

    class Meta:
        unique_together = ("student", "session")

    def __str__(self):
        return f"{self.student} - {self.session} - {self.final_status}"


class AuditLog(models.Model):
    """Tracks every edit made to an attendance record - kills silent lecturer manipulation."""
    record = models.ForeignKey(AttendanceRecord, on_delete=models.CASCADE, related_name="audit_logs")
    edited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    field_changed = models.CharField(max_length=50)
    old_value = models.CharField(max_length=100, blank=True)
    new_value = models.CharField(max_length=100, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.edited_by} changed {self.field_changed} on {self.record} at {self.timestamp}"
