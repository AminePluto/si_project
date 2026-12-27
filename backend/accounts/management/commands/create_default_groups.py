from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group


DEFAULT_GROUPS = [
    "STUDENT",
    "ACCOMMODATION_OFFICER",
    "RESIDENCE_MANAGER",
    "FINANCE_OFFICER",
    "RECEPTION_STAFF",
    "MAINTENANCE_STAFF",
    "ADMIN",
]


class Command(BaseCommand):

    help = "Create default application groups"

    def handle(self, *args, **options):

        for group_name in DEFAULT_GROUPS:

            group, created = Group.objects.get_or_create(
                name=group_name
            )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created group: {group_name}"
                    )
                )
            else:
                self.stdout.write(
                    f"Group already exists: {group_name}"
                )