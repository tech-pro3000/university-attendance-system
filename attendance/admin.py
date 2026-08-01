import csv
from io import TextIOWrapper

from django.contrib import admin
from django import forms
from django.contrib import messages
from django.contrib.auth.admin import UserAdmin
from django.shortcuts import render, redirect
from django.urls import path, reverse
from django.utils.html import format_html
from .models import (
    User, Course, Enrollment, CourseLecturer, Session,
    SignInQRCode, SignOutCode, AttendanceRecord, AuditLog,
)


class CsvImportForm(forms.Form):
    csv_file = forms.FileField()


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    change_list_template = "admin/attendance/user/change_list.html"
    list_display = [
        "username", "first_name", "last_name", "role", "matric_number",
        "staff_id", "level", "department", "is_activated",
    ]
    list_filter = ["role", "department", "level", "is_activated"]
    search_fields = ["username", "first_name", "last_name", "matric_number", "staff_id"]
    fieldsets = UserAdmin.fieldsets + (
        ("Attendance System Info", {"fields": (
            "role", "matric_number", "staff_id", "level", "department", "is_activated",
        )}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Attendance System Info", {"fields": (
            "role", "matric_number", "staff_id", "level", "department", "is_activated",
        )}),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "import-students/",
                self.admin_site.admin_view(self.import_students_view),
                name="attendance_user_import_students",
            ),
            path(
                "import-lecturers/",
                self.admin_site.admin_view(self.import_lecturers_view),
                name="attendance_user_import_lecturers",
            ),
        ]
        return custom_urls + urls

    def import_students_view(self, request):
        return self._import_users_view(
            request=request,
            role=User.Role.STUDENT,
            title="Import students from CSV",
            required_fields=["matric_number", "first_name", "last_name", "level", "department", "course_codes"],
        )

    def import_lecturers_view(self, request):
        return self._import_users_view(
            request=request,
            role=User.Role.LECTURER,
            title="Import lecturers from CSV",
            required_fields=["staff_id", "first_name", "last_name", "department", "course_codes"],
        )

    def _import_users_view(self, request, role, title, required_fields):
        if request.method == "POST":
            form = CsvImportForm(request.POST, request.FILES)
            if form.is_valid():
                summary = self._process_csv_import(form.cleaned_data["csv_file"], role, required_fields)
                self._show_import_summary(request, summary)
                return redirect(reverse("admin:attendance_user_changelist"))
        else:
            form = CsvImportForm()

        context = {
            **self.admin_site.each_context(request),
            "title": title,
            "form": form,
            "required_fields": required_fields,
            "opts": self.model._meta,
        }
        return render(request, "admin/attendance/user/import_csv.html", context)

    def _process_csv_import(self, csv_file, role, required_fields):
        decoded_file = TextIOWrapper(csv_file.file, encoding="utf-8-sig")
        reader = csv.DictReader(decoded_file)
        summary = {
            "created": 0,
            "duplicate_rows": [],
            "missing_course_rows": [],
            "invalid_rows": [],
        }

        missing_headers = [field for field in required_fields if field not in (reader.fieldnames or [])]
        if missing_headers:
            summary["invalid_rows"].append(f"Missing required header(s): {', '.join(missing_headers)}")
            return summary

        for row_number, row in enumerate(reader, start=2):
            cleaned = {key: (value or "").strip() for key, value in row.items()}
            identifier_field = "matric_number" if role == User.Role.STUDENT else "staff_id"
            identifier = cleaned.get(identifier_field, "")
            course_codes = [
                code.strip().upper()
                for code in cleaned.get("course_codes", "").split(",")
                if code.strip()
            ]

            if not identifier:
                summary["invalid_rows"].append(f"Row {row_number}: missing {identifier_field}.")
                continue

            if User.objects.filter(**{identifier_field: identifier}).exists():
                summary["duplicate_rows"].append(f"Row {row_number}: {identifier}.")
                continue

            courses = list(Course.objects.filter(code__in=course_codes))
            found_codes = {course.code for course in courses}
            missing_codes = [code for code in course_codes if code not in found_codes]
            if missing_codes:
                summary["missing_course_rows"].append(
                    f"Row {row_number}: {identifier} missing course(s): {', '.join(missing_codes)}."
                )
                continue

            user_kwargs = {
                "username": identifier.lower(),
                "first_name": cleaned.get("first_name", ""),
                "last_name": cleaned.get("last_name", ""),
                "role": role,
                "department": cleaned.get("department", ""),
                "is_activated": False,
            }
            if role == User.Role.STUDENT:
                user_kwargs["matric_number"] = identifier
                user_kwargs["level"] = cleaned.get("level") or None
            else:
                user_kwargs["staff_id"] = identifier

            user = User(**user_kwargs)
            user.set_unusable_password()
            user.save()

            for course in courses:
                if role == User.Role.STUDENT:
                    Enrollment.objects.get_or_create(student=user, course=course)
                else:
                    CourseLecturer.objects.get_or_create(lecturer=user, course=course)
            summary["created"] += 1

        return summary

    def _show_import_summary(self, request, summary):
        duplicate_count = len(summary["duplicate_rows"])
        missing_course_count = len(summary["missing_course_rows"])
        invalid_count = len(summary["invalid_rows"])
        self.message_user(
            request,
            (
                f"Import complete: {summary['created']} created, "
                f"{duplicate_count} skipped duplicate(s), "
                f"{missing_course_count} skipped for missing course code(s), "
                f"{invalid_count} invalid row(s)."
            ),
            messages.SUCCESS if not (missing_course_count or invalid_count) else messages.WARNING,
        )
        for detail in summary["duplicate_rows"] + summary["missing_course_rows"] + summary["invalid_rows"]:
            self.message_user(request, detail, messages.WARNING)

    def import_students_link(self):
        url = reverse("admin:attendance_user_import_students")
        return format_html('<a class="button" href="{}">Import students CSV</a>', url)

    def import_lecturers_link(self):
        url = reverse("admin:attendance_user_import_lecturers")
        return format_html('<a class="button" href="{}">Import lecturers CSV</a>', url)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "department"]
    search_fields = ["code", "title"]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["student", "course"]
    list_filter = ["course"]


@admin.register(CourseLecturer)
class CourseLecturerAdmin(admin.ModelAdmin):
    """This is where the HOD (or you, for MVP) assigns lecturers to courses - no custom UI needed."""
    list_display = ["lecturer", "course"]


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ["course", "lecturer", "date", "start_time", "status"]
    list_filter = ["status", "course"]


@admin.register(SignInQRCode)
class SignInQRCodeAdmin(admin.ModelAdmin):
    list_display = ["session", "code_value", "created_at"]


@admin.register(SignOutCode)
class SignOutCodeAdmin(admin.ModelAdmin):
    list_display = ["session", "code_value", "issued_at", "expires_at"]


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ["student", "session", "sign_in_status", "final_status"]
    list_filter = ["final_status", "session__course"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["record", "edited_by", "field_changed", "old_value", "new_value", "timestamp"]
    readonly_fields = ["record", "edited_by", "field_changed", "old_value", "new_value", "timestamp"]
