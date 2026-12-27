import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from config import settings
from .managers import UserManager


############
#USER
class User(AbstractUser):
    class Meta(AbstractUser.Meta):
        permissions = [
            # Dashboard
            ("view_dashboard", "Can view dashboard"),
            # Students
            ("view_students", "Can view students"),
            # Applications
            ("view_applications", "Can view applications"),
            ("process_applications", "Can process applications"),
            # Residences
            ("view_residences", "Can view residences"),
            ("manage_residences", "Can manage residences"),
            # Buildings
            ("view_buildings", "Can view buildings"),
            ("manage_buildings", "Can manage buildings"),
            ("manage_floors", "Can manage floors"),
            ("manage_flats", "Can manage flats"),

            # Accommodation
            ("view_accommodation_units", "Can view accommodation units"),
            ("manage_accommodation_units", "Can manage accommodation units"),
            ("manage_accommodation_types", "Can manage accommodation types"),
            ("manage_unit_facilities", "Can manage unit facilities"),
            ("manage_unit_unavailability", "Can manage unit unavailability"),
            ("view_unit_status_history", "Can view unit status history"),

            # Bookings
            ("view_bookings", "Can view bookings"),
            ("manage_bookings", "Can manage bookings"),
            # Inspections
            ("manage_inspections", "Can manage inspections"),

            # Finance
            ("view_financial_records", "Can view financial records"),
            ("manage_invoices", "Can manage invoices"),
            ("record_payments", "Can record payments"),
            ("manage_deposits", "Can manage security deposits"),

            # Maintenance
            ("view_maintenance", "Can view maintenance"),
            ("manage_maintenance", "Can manage maintenance"),

            # Complaints and staff
            ("manage_complaints", "Can manage complaints"),
            ("manage_staff", "Can manage staff"),
        ]

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        LOCKED = "LOCKED", "Locked"
        DISABLED = "DISABLED", "Disabled"

    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        related_name="accounts_users",
        related_query_name="accounts_user",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="accounts_users",
        related_query_name="accounts_user",
    )

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    username = None

    email = models.EmailField(
        unique=True
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = [
        "first_name",
        "last_name"
    ]

    objects = UserManager()

    def save(self, *args, **kwargs):
        # Synchronize Django authentication with account status.
        self.is_active = self.status == self.Status.ACTIVE

        super().save(*args, **kwargs)

    def __str__(self):
        return self.email

##########
#STUDENT
class Student(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )

    university = models.ForeignKey(
        "University",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="students"
    )

    student_number = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    course = models.CharField(max_length=255, blank=True)
    study_level = models.CharField(max_length=100, blank=True)

    academic_period = models.ForeignKey(
        "AcademicPeriod",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="students"
    )

    current_address = models.TextField(blank=True)

    intended_arrival_date = models.DateField(
        null=True,
        blank=True
    )

    emergency_contact_name = models.CharField(
        max_length=200,
        blank=True
    )

    emergency_contact_phone = models.CharField(
        max_length=30,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["university", "student_number"],
                name="unique_student_number_per_university"
            )
        ]

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"


#############
#STAFF
class StaffMember(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_profile"
    )

    employee_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    job_title = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"

########################
class University(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=255)
    address = models.TextField(blank=True)
    website = models.URLField(blank=True)

    def __str__(self):
        return self.name


class AcademicPeriod(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self):
        return self.name

class StudentDocument(models.Model):

    class DocumentType(models.TextChoices):
        ENROLMENT_PROOF = "ENROLMENT_PROOF", "Proof of enrolment"
        ADMISSION_LETTER = "ADMISSION_LETTER", "Admission letter"
        IDENTITY_DOCUMENT = "IDENTITY_DOCUMENT", "Identity document"
        OTHER = "OTHER", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices
    )

    file = models.FileField(
        upload_to="student_documents/"
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_student_documents"
    )

    verified_at = models.DateTimeField(null=True, blank=True)

    rejection_reason = models.TextField(blank=True)

    def __str__(self):
        return f"{self.student} - {self.document_type}"

class Notification(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    title = models.CharField(max_length=255)

    message = models.TextField()

    link = models.CharField(
        max_length=255,
        blank=True
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["user", "is_read", "created_at"],
                name="notification_user_read_idx"
            )
        ]

    def __str__(self):
        return self.title

class UserFavourite(models.Model):

    class Feature(models.TextChoices):
        DASHBOARD = "DASHBOARD", "Dashboard"
        APPLICATIONS = "APPLICATIONS", "Applications"
        RESIDENCES = "RESIDENCES", "Residences"
        BOOKINGS = "BOOKINGS", "Bookings"
        PAYMENTS = "PAYMENTS", "Payments"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        COMPLAINTS = "COMPLAINTS", "Complaints"
        PROFILE = "PROFILE", "My Profile"
        DOCUMENTS = "DOCUMENTS", "Documents"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favourites"
    )

    feature_key = models.CharField(
        max_length=100,
        choices=Feature.choices
    )

    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order"]

        constraints = [
            models.UniqueConstraint(
                fields=["user", "feature_key"],
                name="unique_user_favourite"
            )
        ]

class AuditLog(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs"
    )

    action = models.CharField(max_length=100)

    entity_type = models.CharField(max_length=100)

    entity_id = models.UUIDField(null=True, blank=True)

    old_values = models.JSONField(null=True, blank=True)

    new_values = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]