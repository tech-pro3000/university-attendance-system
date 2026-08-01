"""Helpers for bulk student roster CSV import."""

from django.db import transaction

from .models import User, Enrollment


def split_full_name(full_name):
    """Split full_name on the first space into (first_name, last_name)."""
    full_name = (full_name or "").strip()
    if not full_name:
        return "", ""
    parts = full_name.split(" ", 1)
    first_name = parts[0]
    last_name = parts[1].strip() if len(parts) > 1 else ""
    return first_name, last_name


def process_roster_row(row, course, row_number):
    """
    Process one CSV row for roster import.

    Returns a dict with keys:
      - status: "created" | "enrolled_existing" | "already_enrolled" | "error"
      - matric_number: str
      - reason: str (only when status is "error")
    """
    matric_number = (row.get("matric_number") or "").strip()
    if not matric_number:
        return {
            "status": "error",
            "matric_number": matric_number,
            "reason": "matric_number is required.",
            "row": row_number,
        }

    full_name = (row.get("full_name") or "").strip()
    email = (row.get("email") or "").strip()
    level = (row.get("level") or "").strip() or None
    if level and not level.upper().endswith("L"):
        level = level.upper() + "L"

    if level and level not in User.Level.values:
        return {
            "status": "error",
            "matric_number": matric_number,
            "reason": f"Invalid level '{level}'.",
            "row": row_number,
        }

    first_name, last_name = split_full_name(full_name)

    try:
        with transaction.atomic():
            user = User.objects.filter(matric_number=matric_number).first()
            created_user = False

            if user is None:
                user = User(
                    username=matric_number.replace("/", "-"),
                    role=User.Role.STUDENT,
                    matric_number=matric_number,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    level=level,
                    is_activated=False,
                )
                user.set_unusable_password()
                user.save()
                created_user = True
            elif user.role != User.Role.STUDENT:
                return {
                    "status": "error",
                    "matric_number": matric_number,
                    "reason": "A non-student account already exists for this matric number.",
                    "row": row_number,
                }

            _, enrollment_created = Enrollment.objects.get_or_create(
                student=user,
                course=course,
            )

            if not enrollment_created:
                return {
                    "status": "already_enrolled",
                    "matric_number": matric_number,
                    "row": row_number,
                }

            if created_user:
                return {
                    "status": "created",
                    "matric_number": matric_number,
                    "row": row_number,
                }

            return {
                "status": "enrolled_existing",
                "matric_number": matric_number,
                "row": row_number,
            }
    except Exception as exc:
        return {
            "status": "error",
            "matric_number": matric_number,
            "reason": str(exc),
            "row": row_number,
        }