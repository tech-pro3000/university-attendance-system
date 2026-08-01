from django.core.management.base import BaseCommand
from attendance.models import User, Course, Enrollment, CourseLecturer


class Command(BaseCommand):
    help = "Creates a demo lecturer, a course, and a few enrolled students for quick local testing."

    def handle(self, *args, **options):
        course, _ = Course.objects.get_or_create(
            code="CSC301", title="Data Structures and Algorithms", department="Computer Science"
        )

        lecturer, created = User.objects.get_or_create(
            username="drokafor",
            defaults=dict(
                first_name="Ada", last_name="Okafor", role="lecturer",
                department="Computer Science", staff_id="CS-STAFF-001",
                is_activated=True,
            ),
        )
        if created:
            lecturer.set_password("password123")
            lecturer.save()
        elif not lecturer.is_activated:
            lecturer.is_activated = True
            lecturer.save(update_fields=["is_activated"])
        CourseLecturer.objects.get_or_create(lecturer=lecturer, course=course)

        students_data = [
            ("franklin", "Franklin", "Eze", "2020/123456"),
            ("chidi", "Chidi", "Nwosu", "2020/654321"),
            ("amaka", "Amaka", "Obi", "2020/111222"),
        ]
        for username, first, last, matric in students_data:
            student, created = User.objects.get_or_create(
                username=username,
                defaults=dict(
                    first_name=first, last_name=last, role="student",
                    matric_number=matric, department="Computer Science",
                    level="300L", is_activated=True,
                ),
            )
            if created:
                student.set_password("password123")
                student.save()
            elif not student.is_activated:
                student.is_activated = True
                student.save(update_fields=["is_activated"])
            Enrollment.objects.get_or_create(student=student, course=course)

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready:\n"
            "  Lecturer  -> username: drokafor   password: password123\n"
            "  Students  -> franklin / chidi / amaka   password: password123 (all enrolled in CSC301)\n"
        ))
