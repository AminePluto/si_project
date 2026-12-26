from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import StaffMember, Student, University, User
from accounts.role_choices import STAFF_ROLE_NAMES


class Command(BaseCommand):
    help = "Create a missing profile for a verified student account."

    def add_arguments(self, parser):
        parser.add_argument("user_id")
        parser.add_argument(
            "--confirm-genuine-student",
            action="store_true",
            required=True,
            help="Confirm that this account belongs to a verified student.",
        )
        parser.add_argument("--university-id")
        parser.add_argument("--student-number")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            user = User.objects.select_for_update().get(pk=options["user_id"])
        except (User.DoesNotExist, ValueError):
            raise CommandError("No account exists with that user ID.")

        if not user.groups.filter(name="STUDENT").exists():
            raise CommandError("The account is not assigned to the STUDENT group.")

        staff_groups = ("ADMIN", *STAFF_ROLE_NAMES)
        if (
            user.is_staff
            or user.is_superuser
            or user.groups.filter(name__in=staff_groups).exists()
            or StaffMember.objects.filter(user=user).exists()
        ):
            raise CommandError(
                "Administrator and staff accounts cannot receive student profiles."
            )

        if Student.objects.filter(user=user).exists():
            raise CommandError("This account already has a Student profile.")

        university = None
        if options["university_id"]:
            try:
                university = University.objects.get(pk=options["university_id"])
            except (University.DoesNotExist, ValueError):
                raise CommandError("No university exists with that ID.")

        student_number = options["student_number"] or None
        if student_number:
            existing_students = Student.objects.filter(
                student_number=student_number,
                university=university,
            )
            if existing_students.exists():
                raise CommandError(
                    "That student number is already used for this university."
                )

        Student.objects.create(
            user=user,
            university=university,
            student_number=student_number,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created a Student profile for account {user.pk}."
            )
        )
