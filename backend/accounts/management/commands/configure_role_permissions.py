from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import Group, Permission


ROLE_PERMISSIONS = {

    "STUDENT": [
    "view_residences",
    "view_buildings",
    "view_accommodation_units",
    ],

    "ACCOMMODATION_OFFICER": [
        "view_dashboard",
        "view_students",
        "view_applications",
        "process_applications",
        "view_residences",
        "view_bookings",
        "manage_bookings",
    ],

    "RESIDENCE_MANAGER": [
        "view_dashboard",

        "view_buildings",
        "manage_buildings",
        "manage_floors",
        "manage_flats",

        "view_accommodation_units",
        "manage_accommodation_units",
        "manage_accommodation_types",
        "manage_unit_facilities",
        "manage_unit_unavailability",
        "view_unit_status_history",


        "view_bookings",
        "manage_bookings",
        "manage_inspections",
        "view_maintenance",
        "manage_maintenance",
        "manage_complaints",
    ],

    "FINANCE_OFFICER": [
        "view_dashboard",
        "view_financial_records",
        "manage_invoices",
        "record_payments",
        "manage_deposits",
    ],

    "RECEPTION_STAFF": [
        "view_dashboard",
        "view_residences",
        "view_bookings",
        "manage_inspections",
    ],

    "MAINTENANCE_STAFF": [
        "view_dashboard",
        "view_residences",
        "view_maintenance",
        "manage_maintenance",
    ],

    "ADMIN": [
        "view_dashboard",
        "view_students",
        "view_applications",
        "process_applications",
        "view_residences",
        "manage_residences",
        "manage_accommodation_units",
        "view_bookings",
        "manage_bookings",
        "manage_inspections",
        "view_financial_records",
        "manage_invoices",
        "record_payments",
        "manage_deposits",
        "view_maintenance",
        "manage_maintenance",
        "manage_complaints",
        "manage_staff",
    ],
}


class Command(BaseCommand):

    help = "Configure application permissions for each role"

    def handle(self, *args, **options):

        for role_name, permission_codes in ROLE_PERMISSIONS.items():

            group, _ = Group.objects.get_or_create(
                name=role_name
            )

            permissions = Permission.objects.filter(
                content_type__app_label="accounts",
                codename__in=permission_codes
            )

            found_codes = set(
                permissions.values_list("codename", flat=True)
            )

            missing_codes = set(permission_codes) - found_codes

            if missing_codes:
                raise CommandError(
                    f"Missing permissions for {role_name}: "
                    f"{', '.join(sorted(missing_codes))}"
                )

            # Synchronize this group's permissions with the configuration.
            group.permissions.set(permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Configured {role_name}: "
                    f"{len(permission_codes)} permissions"
                )
            )