from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from accounts.models import StaffMember




# =========================================================
# RESIDENCE
# =========================================================

class Residence(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        MAINTENANCE = "maintenance", "Maintenance"


    code = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    address = models.TextField()
    borough = models.CharField(max_length=100)
    postcode = models.CharField(max_length=20)

    latitude = models.FloatField()
    longitude = models.FloatField()

    telephone = models.CharField(max_length=30)
    email = models.EmailField()

    manager = models.ForeignKey(
        StaffMember,
        on_delete=models.PROTECT,
        related_name="managed_residences"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    def __str__(self):
        return f"{self.name} ({self.code})"


# =========================================================
# BUILDING
# =========================================================

class Building(models.Model):
    name = models.CharField(max_length=100, unique=True)
    residence = models.ForeignKey(
        Residence,
        on_delete=models.PROTECT,
        related_name="buildings",
    )

    def __str__(self):
        return self.name


# =========================================================
# FLOOR
# =========================================================

class Floor(models.Model):
    building = models.ForeignKey(
        Building,
        on_delete=models.CASCADE,
        related_name="floors"
    )
    floor_number = models.IntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["building", "floor_number"],
                name="unique_floor_per_building"
            )
        ]
        ordering = ["building", "floor_number"]

    def __str__(self):
        return f"{self.building.name} - Floor {self.floor_number}"


# =========================================================
# FLAT
# =========================================================

class Flat(models.Model):
    floor = models.ForeignKey(
        Floor,
        on_delete=models.CASCADE,
        related_name="flats"
    )
    flat_number = models.IntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["floor", "flat_number"],
                name="unique_flat_per_floor"
            )
        ]
        ordering = ["floor", "flat_number"]

    def __str__(self):
        return f"Flat {self.flat_number} - {self.floor}"


# =========================================================
# ACCOMMODATION TYPE
# =========================================================

class AccommodationType(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


# =========================================================
# ACCOMMODATION UNIT
# =========================================================

class AccommodationUnit(models.Model):



    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        OCCUPIED = "occupied", "Occupied"
        MAINTENANCE = "maintenance", "Maintenance"
        UNAVAILABLE = "unavailable", "Unavailable"

    code = models.IntegerField(unique=True)

    flat = models.ForeignKey(
        Flat,
        on_delete=models.CASCADE,
        related_name="accommodation_units"
    )

    type = models.ForeignKey(
        AccommodationType,
        on_delete=models.PROTECT,
        related_name="units"
    )

    room_number = models.IntegerField()
    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    floor_area = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    description = models.TextField(blank=True)

    private_bathroom = models.BooleanField(default=False)
    furnished = models.BooleanField(default=False)
    accessible = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["flat", "room_number"],
                name="unique_room_per_flat"
            )
        ]
        ordering = ["flat", "room_number"]

    def __str__(self):
        return f"Unit {self.code} - Room {self.room_number}"


# =========================================================
# UNIT STATUS HISTORY
# =========================================================

class UnitStatusHistory(models.Model):

    unit = models.ForeignKey(
        AccommodationUnit,
        on_delete=models.CASCADE,
        related_name="status_history"
    )

    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)

    changed_by = models.ForeignKey(
        StaffMember,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="unit_status_changes"
    )

    changed_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self):
        return f"Unit {self.unit.code}: {self.old_status} -> {self.new_status}"


# =========================================================
# UNIT FACILITY
# =========================================================

class UnitFacility(models.Model):

    unit = models.ForeignKey(
        AccommodationUnit,
        on_delete=models.CASCADE,
        related_name="facilities"
    )

    name = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["unit", "name"],
                name="unique_facility_per_unit"
            )
        ]
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} - Unit {self.unit.code}"


# =========================================================
# UNIT UNAVAILABILITY
# =========================================================

class UnitUnavailability(models.Model):

    unit = models.ForeignKey(
        AccommodationUnit,
        on_delete=models.CASCADE,
        related_name="unavailability_periods"
    )

    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    reason = models.TextField()

    class Meta:
        ordering = ["start_date"]

    def clean(self):
        if self.end_date <= self.start_date:
            raise ValidationError(
                "The end date must be later than the start date."
            )

        overlapping_periods = UnitUnavailability.objects.filter(
            unit=self.unit,
            start_date__lt=self.end_date,
            end_date__gt=self.start_date
        )

        if self.pk:
            overlapping_periods = overlapping_periods.exclude(pk=self.pk)

        if overlapping_periods.exists():
            raise ValidationError(
                "This unit already has an overlapping unavailability period."
            )

    def __str__(self):
        return f"Unit {self.unit.code} unavailable from {self.start_date}"
