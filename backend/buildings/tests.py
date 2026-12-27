
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import StaffMember

from .models import (
    Residence,
    Building,
    Floor,
    Flat,
    AccommodationType,
    AccommodationUnit,
    UnitFacility,
    UnitStatusHistory,
    UnitUnavailability,
)


User = get_user_model()


class BuildingsAPITests(APITestCase):

    API = "/api/v1/buildings/"

    PERMISSIONS = [
        "view_residences",
        "manage_residences",
        "view_buildings",
        "manage_buildings",
        "manage_floors",
        "manage_flats",
        "view_accommodation_units",
        "manage_accommodation_units",
        "manage_accommodation_types",
        "manage_unit_facilities",
        "view_unit_status_history",
        "manage_unit_unavailability",
    ]

    @classmethod
    def setUpTestData(cls):
        content_type = ContentType.objects.get_for_model(User)

        cls.permissions = []

        for codename in cls.PERMISSIONS:
            permission, _ = Permission.objects.get_or_create(
                content_type=content_type,
                codename=codename,
                defaults={"name": codename.replace("_", " ").title()},
            )
            cls.permissions.append(permission)

        cls.manager_group, _ = Group.objects.get_or_create(
            name="RESIDENCE_MANAGER"
        )

    def setUp(self):
        self.manager_a, self.staff_a = self.create_manager(
            "manager-a@example.test", "MGR-001"
        )

        self.manager_b, self.staff_b = self.create_manager(
            "manager-b@example.test", "MGR-002"
        )

        self.student = User.objects.create_user(
            email="student@example.test",
            password="StudentTest!2026",
        )

        self.residence_a = self.create_residence(
            self.staff_a, 1001, "Residence A"
        )

        self.residence_b = self.create_residence(
            self.staff_b, 1002, "Residence B"
        )

        self.building_a = Building.objects.create(
            name="Building A",
            residence=self.residence_a,
        )

        self.building_b = Building.objects.create(
            name="Building B",
            residence=self.residence_b,
        )

        self.floor_a = Floor.objects.create(
            building=self.building_a,
            floor_number=1,
        )

        self.floor_b = Floor.objects.create(
            building=self.building_b,
            floor_number=1,
        )

        self.flat_a = Flat.objects.create(
            floor=self.floor_a,
            flat_number=101,
        )

        self.flat_b = Flat.objects.create(
            floor=self.floor_b,
            flat_number=201,
        )

        self.accommodation_type = AccommodationType.objects.create(
            name="Single Room"
        )

        self.unit_a = self.create_unit(
            2001, self.flat_a
        )

        self.unit_b = self.create_unit(
            2002, self.flat_b
        )

        self.client.force_authenticate(user=self.manager_a)

    def create_manager(self, email, employee_number):
        user = User.objects.create_user(
            email=email,
            password="ManagerTest!2026",
            first_name="Test",
            last_name="Manager",
        )

        staff = StaffMember.objects.create(
            user=user,
            employee_number=employee_number,
            job_title="Residence Manager",
        )

        user.groups.add(self.manager_group)
        user.user_permissions.add(*self.permissions)

        return user, staff

    def create_residence(self, manager, code, name):
        return Residence.objects.create(
            code=code,
            name=name,
            address="1 Test Street",
            borough="Test Borough",
            postcode="AB1 2CD",
            latitude=51.5,
            longitude=-0.1,
            telephone="02000000000",
            email=f"{code}@example.test",
            manager=manager,
            status=Residence.Status.ACTIVE,
        )

    def create_unit(self, code, flat):
        return AccommodationUnit.objects.create(
            code=code,
            flat=flat,
            type=self.accommodation_type,
            room_number=1,
            capacity=1,
            floor_area=15,
        )

    def url(self, resource, pk=None, action=None):
        result = f"{self.API}{resource}/"

        if pk is not None:
            result += f"{pk}/"

        if action:
            result += f"{action}/"

        return result

    # ---------------------------------------------------------
    # Authentication and permissions
    # ---------------------------------------------------------

    def test_unauthenticated_user_cannot_access_api(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.url("residences"))

        self.assertIn(response.status_code, [401, 403])

    def test_user_without_permissions_cannot_access_api(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url("residences"))

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_can_login_and_obtain_jwt(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {
                "email": "manager-a@example.test",
                "password": "ManagerTest!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_manager_without_manage_buildings_permission_cannot_create_building(self):
        permission = Permission.objects.get(
            content_type=ContentType.objects.get_for_model(User),
            codename="manage_buildings",
        )

        self.manager_a.user_permissions.remove(permission)

        # Django caches permissions on the user instance.
        self.manager_a.__dict__.pop("_perm_cache", None)
        self.manager_a.__dict__.pop("_user_perm_cache", None)
        self.manager_a.__dict__.pop("_group_perm_cache", None)

        response = self.client.post(
            self.url("buildings"),
            {
                "name": "Unauthorized Building",
                "residence": self.residence_a.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # ---------------------------------------------------------
    # Residence ownership
    # ---------------------------------------------------------

    def test_manager_only_sees_own_residences(self):
        response = self.client.get(self.url("residences"))

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            str(item["id"])
            for item in response.data
        }

        self.assertIn(str(self.residence_a.pk), returned_ids)
        self.assertNotIn(str(self.residence_b.pk), returned_ids)

    def test_manager_cannot_access_foreign_residence(self):
        response = self.client.get(
            self.url("residences", self.residence_b.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_access_foreign_building(self):
        response = self.client.get(
            self.url("buildings", self.building_b.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_access_foreign_floor(self):
        response = self.client.get(
            self.url("floors", self.floor_b.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_access_foreign_flat(self):
        response = self.client.get(
            self.url("flats", self.flat_b.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_access_foreign_unit(self):
        response = self.client.get(
            self.url("accommodation-units", self.unit_b.pk)
        )

        self.assertEqual(response.status_code, 404)

    # ---------------------------------------------------------
    # Buildings, floors and flats
    # ---------------------------------------------------------

    def test_manager_can_create_building_in_own_residence(self):
        response = self.client.post(
            self.url("buildings"),
            {
                "name": "New Building",
                "residence": self.residence_a.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_building_in_foreign_residence(self):
        response = self.client.post(
            self.url("buildings"),
            {
                "name": "Foreign Building",
                "residence": self.residence_b.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_can_create_floor(self):
        response = self.client.post(
            self.url("floors"),
            {
                "building": self.building_a.pk,
                "floor_number": 2,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_foreign_floor(self):
        response = self.client.post(
            self.url("floors"),
            {
                "building": self.building_b.pk,
                "floor_number": 2,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_can_create_flat(self):
        response = self.client.post(
            self.url("flats"),
            {
                "floor": self.floor_a.pk,
                "flat_number": 102,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_foreign_flat(self):
        response = self.client.post(
            self.url("flats"),
            {
                "floor": self.floor_b.pk,
                "flat_number": 202,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_can_update_own_building(self):
        response = self.client.patch(
            self.url("buildings", self.building_a.pk),
            {"name": "Updated Building A"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.building_a.refresh_from_db()

        self.assertEqual(self.building_a.name, "Updated Building A")

    def test_manager_cannot_update_foreign_building(self):
        response = self.client.patch(
            self.url("buildings", self.building_b.pk),
            {"name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.building_b.refresh_from_db()
        self.assertEqual(self.building_b.name, "Building B")

    def test_manager_cannot_delete_foreign_building(self):
        response = self.client.delete(
            self.url("buildings", self.building_b.pk)
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Building.objects.filter(pk=self.building_b.pk).exists()
        )

    # ---------------------------------------------------------
    # Duplicate values and uniqueness
    # ---------------------------------------------------------

    def test_duplicate_residence_code_is_rejected(self):
        response = self.client.post(
            self.url("residences"),
            {
                "code": self.residence_a.code,
                "name": "Duplicate Residence",
                "address": "2 Test Street",
                "borough": "Test Borough",
                "postcode": "AB1 2CD",
                "latitude": 51.5,
                "longitude": -0.1,
                "telephone": "02000000000",
                "email": "duplicate@example.test",
                "manager": self.staff_a.pk,
                "status": "active",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_building_name_is_rejected(self):
        response = self.client.post(
            self.url("buildings"),
            {
                "name": self.building_a.name,
                "residence": self.residence_a.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_floor_number_in_same_building_is_rejected(self):
        response = self.client.post(
            self.url("floors"),
            {
                "building": self.building_a.pk,
                "floor_number": self.floor_a.floor_number,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_flat_number_in_same_floor_is_rejected(self):
        response = self.client.post(
            self.url("flats"),
            {
                "floor": self.floor_a.pk,
                "flat_number": self.flat_a.flat_number,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_accommodation_unit_code_is_rejected(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": self.unit_a.code,
                "flat": self.flat_a.pk,
                "type": self.accommodation_type.pk,
                "room_number": 2,
                "capacity": 1,
                "floor_area": 16,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_room_number_in_same_flat_is_rejected(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": 2003,
                "flat": self.flat_a.pk,
                "type": self.accommodation_type.pk,
                "room_number": self.unit_a.room_number,
                "capacity": 1,
                "floor_area": 16,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_accommodation_type_name_is_rejected(self):
        response = self.client.post(
            self.url("accommodation-types"),
            {"name": self.accommodation_type.name},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # ---------------------------------------------------------
    # Accommodation units
    # ---------------------------------------------------------

    def test_manager_can_create_unit(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": 2003,
                "flat": self.flat_a.pk,
                "type": self.accommodation_type.pk,
                "room_number": 2,
                "capacity": 1,
                "floor_area": 16,
                "description": "Test unit",
                "private_bathroom": False,
                "furnished": True,
                "accessible": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_unit_in_foreign_flat(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": 2004,
                "flat": self.flat_b.pk,
                "type": self.accommodation_type.pk,
                "room_number": 2,
                "capacity": 1,
                "floor_area": 16,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unit_capacity_must_be_positive(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": 2005,
                "flat": self.flat_a.pk,
                "type": self.accommodation_type.pk,
                "room_number": 2,
                "capacity": 0,
                "floor_area": 16,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unit_floor_area_must_be_positive(self):
        response = self.client.post(
            self.url("accommodation-units"),
            {
                "code": 2006,
                "flat": self.flat_a.pk,
                "type": self.accommodation_type.pk,
                "room_number": 2,
                "capacity": 1,
                "floor_area": 0,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_cannot_update_foreign_unit(self):
        response = self.client.patch(
            self.url("accommodation-units", self.unit_b.pk),
            {"description": "Unauthorized update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    # ---------------------------------------------------------
    # Unit facilities
    # ---------------------------------------------------------

    def test_manager_can_create_facility(self):
        response = self.client.post(
            self.url("unit-facilities"),
            {
                "unit": self.unit_a.pk,
                "name": "Wi-Fi",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_cannot_create_foreign_facility(self):
        response = self.client.post(
            self.url("unit-facilities"),
            {
                "unit": self.unit_b.pk,
                "name": "Wi-Fi",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_facility_for_same_unit_is_rejected(self):
        UnitFacility.objects.create(
            unit=self.unit_a,
            name="Wi-Fi",
        )

        response = self.client.post(
            self.url("unit-facilities"),
            {
                "unit": self.unit_a.pk,
                "name": "Wi-Fi",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_cannot_delete_foreign_facility(self):
        facility = UnitFacility.objects.create(
            unit=self.unit_b,
            name="Laundry",
        )

        response = self.client.delete(
            self.url("unit-facilities", facility.pk)
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            UnitFacility.objects.filter(pk=facility.pk).exists()
        )

    # ---------------------------------------------------------
    # Unit status and history
    # ---------------------------------------------------------

    def test_status_change_creates_history(self):
        response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_a.pk,
                "change_status",
            ),
            {
                "status": "occupied",
                "reason": "Student moved in",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.unit_a.refresh_from_db()
        self.assertEqual(self.unit_a.status, "occupied")

        history = UnitStatusHistory.objects.get(unit=self.unit_a)

        self.assertEqual(history.old_status, "available")
        self.assertEqual(history.new_status, "occupied")
        self.assertEqual(history.changed_by, self.staff_a)
        self.assertEqual(history.reason, "Student moved in")

    def test_status_change_rejects_invalid_status(self):
        response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_a.pk,
                "change_status",
            ),
            {"status": "invalid"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            UnitStatusHistory.objects.filter(unit=self.unit_a).count(),
            0,
        )

    def test_status_change_rejects_same_status(self):
        response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_a.pk,
                "change_status",
            ),
            {"status": "available"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            UnitStatusHistory.objects.filter(unit=self.unit_a).count(),
            0,
        )

    def test_manager_cannot_change_foreign_unit_status(self):
        response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_b.pk,
                "change_status",
            ),
            {"status": "occupied"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_each_status_change_creates_one_history_record(self):
        first_response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_a.pk,
                "change_status",
            ),
            {"status": "occupied", "reason": "Student moved in"},
            format="json",
        )

        second_response = self.client.post(
            self.url(
                "accommodation-units",
                self.unit_a.pk,
                "change_status",
            ),
            {"status": "maintenance", "reason": "Repair required"},
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        history = UnitStatusHistory.objects.filter(
            unit=self.unit_a
        ).order_by("changed_at", "pk")

        self.assertEqual(history.count(), 2)

        first, second = list(history)

        self.assertEqual(first.old_status, "available")
        self.assertEqual(first.new_status, "occupied")

        self.assertEqual(second.old_status, "occupied")
        self.assertEqual(second.new_status, "maintenance")

    def test_status_history_cannot_be_created_manually(self):
        response = self.client.post(
            self.url("unit-status-history"),
            {
                "unit": self.unit_a.pk,
                "old_status": "available",
                "new_status": "occupied",
                "changed_by": self.staff_a.pk,
                "reason": "Manual history",
            },
            format="json",
        )

        self.assertIn(response.status_code, [403, 405])

        self.assertEqual(
            UnitStatusHistory.objects.filter(unit=self.unit_a).count(),
            0,
        )

    # ---------------------------------------------------------
    # Unavailability
    # ---------------------------------------------------------

    def make_unavailability_payload(self, unit, start, end):
        return {
            "unit": unit.pk,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "reason": "Maintenance",
        }

    def test_manager_can_create_unavailability(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=3)

        response = self.client.post(
            self.url("unit-unavailability"),
            self.make_unavailability_payload(
                self.unit_a, start, end
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_unavailability_rejects_end_before_start(self):
        start = timezone.now() + timedelta(days=10)
        end = start - timedelta(hours=1)

        response = self.client.post(
            self.url("unit-unavailability"),
            self.make_unavailability_payload(
                self.unit_a, start, end
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unavailability_rejects_equal_dates(self):
        start = timezone.now() + timedelta(days=10)

        response = self.client.post(
            self.url("unit-unavailability"),
            self.make_unavailability_payload(
                self.unit_a, start, start
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unavailability_rejects_overlap(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=5)

        UnitUnavailability.objects.create(
            unit=self.unit_a,
            start_date=start,
            end_date=end,
            reason="Existing maintenance",
        )

        response = self.client.post(
            self.url("unit-unavailability"),
            self.make_unavailability_payload(
                self.unit_a,
                start + timedelta(days=1),
                end + timedelta(days=1),
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_manager_cannot_create_foreign_unavailability(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=2)

        response = self.client.post(
            self.url("unit-unavailability"),
            self.make_unavailability_payload(
                self.unit_b, start, end
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unavailability_can_be_updated_without_changing_dates(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=3)

        unavailability = UnitUnavailability.objects.create(
            unit=self.unit_a,
            start_date=start,
            end_date=end,
            reason="Old reason",
        )

        response = self.client.patch(
            self.url("unit-unavailability", unavailability.pk),
            {"reason": "Updated reason"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        unavailability.refresh_from_db()
        self.assertEqual(unavailability.reason, "Updated reason")

    def test_unavailability_update_rejects_overlapping_dates(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=5)

        UnitUnavailability.objects.create(
            unit=self.unit_a,
            start_date=start,
            end_date=end,
            reason="Existing maintenance",
        )

        second_start = end + timedelta(days=2)
        second_end = second_start + timedelta(days=3)

        second = UnitUnavailability.objects.create(
            unit=self.unit_a,
            start_date=second_start,
            end_date=second_end,
            reason="Second maintenance",
        )

        response = self.client.patch(
            self.url("unit-unavailability", second.pk),
            {
                "start_date": (start + timedelta(days=1)).isoformat(),
                "end_date": (end - timedelta(days=1)).isoformat(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        second.refresh_from_db()
        self.assertEqual(second.start_date, second_start)
        self.assertEqual(second.end_date, second_end)

    def test_manager_cannot_update_foreign_unavailability(self):
        start = timezone.now() + timedelta(days=10)
        end = start + timedelta(days=2)

        unavailability = UnitUnavailability.objects.create(
            unit=self.unit_b,
            start_date=start,
            end_date=end,
            reason="Foreign maintenance",
        )

        response = self.client.patch(
            self.url("unit-unavailability", unavailability.pk),
            {"reason": "Unauthorized update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        unavailability.refresh_from_db()
        self.assertEqual(unavailability.reason, "Foreign maintenance")

    # ---------------------------------------------------------
    # Deletion
    # ---------------------------------------------------------

    def test_manager_can_delete_own_facility(self):
        facility = UnitFacility.objects.create(
            unit=self.unit_a,
            name="Laundry",
        )

        response = self.client.delete(
            self.url("unit-facilities", facility.pk)
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            UnitFacility.objects.filter(pk=facility.pk).exists()
        )
