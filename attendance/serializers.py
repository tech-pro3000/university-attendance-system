from rest_framework import serializers
from .models import (
    User, Course, Enrollment, CourseLecturer, Session,
    SignInQRCode, SignOutCode, AttendanceRecord, AuditLog
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email",
                  "role", "matric_number", "staff_id", "level", "department",
                  "is_activated"]


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "code", "title", "department"]


class RosterImportSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, value):
        if value.size == 0:
            raise serializers.ValidationError("Uploaded file is empty.")
        if not value.name.lower().endswith(".csv"):
            raise serializers.ValidationError("Uploaded file must be a CSV.")
        return value


class AccountActivationSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)


class SessionSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source="course.code", read_only=True)
    end_time = serializers.DateTimeField(read_only=True)
    ontime_deadline = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Session
        fields = [
            "id", "course", "course_code", "lecturer", "date", "start_time",
            "total_duration_minutes", "ontime_cutoff_minutes", "status",
            "end_time", "ontime_deadline",
        ]
        read_only_fields = ["lecturer", "status"]

    def validate(self, attrs):
        request = self.context.get("request")
        course = attrs.get("course")
        if request is not None and course is not None:
            if not CourseLecturer.objects.filter(lecturer=request.user, course=course).exists():
                raise serializers.ValidationError(
                    {"course": "You are not assigned to teach this course."}
                )
        return attrs


class SignInQRCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SignInQRCode
        fields = ["id", "session", "code_value", "created_at"]
        read_only_fields = ["code_value", "created_at"]


class SignOutCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SignOutCode
        fields = ["id", "session", "code_value", "issued_at", "expires_at"]
        read_only_fields = ["code_value", "issued_at", "expires_at"]


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    matric_number = serializers.CharField(source="student.matric_number", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            "id", "student", "student_name", "matric_number", "session",
            "signed_in_at", "sign_in_status", "signed_out_at", "final_status",
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    edited_by_name = serializers.CharField(source="edited_by.get_full_name", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "record", "edited_by", "edited_by_name",
                  "field_changed", "old_value", "new_value", "timestamp"]
        read_only_fields = ["edited_by", "timestamp"]
