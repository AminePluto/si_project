import os
import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager

def student_document_upload_path(instance, filename):
    """
    Store documents at:
        student_documents/<owner-user-uuid>/<random-hex>.<ext>
    """
    extension = os.path.splitext(filename)[1].lower()
    owner_id = instance.student.user_id
    return f"student_documents/{owner_id}/{uuid.uuid4().hex}{extension}"

############
#USER
class User(AbstractUser):
    class Meta(AbstractUser.Meta):
        permissions = [
            ("view_dashboard", "Can view dashboard"),
            ("view_students", "Can view students"),
            ("view_applications", "Can view applications"),
            ("process_applications", "Can process applications"),
            ("view_residences", "Can view residences"),
            ("manage_residences", "Can manage residences"),
            ("manage_accommodation_units", "Can manage accommodation units"),
            ("view_bookings", "Can view bookings"),
            ("manage_bookings", "Can manage bookings"),
            ("manage_inspections", "Can manage inspections"),
            ("view_financial_records", "Can view financial records"),
            ("manage_invoices", "Can manage invoices"),
            ("record_payments", "Can record payments"),
            ("manage_deposits", "Can manage security deposits"),
            ("view_maintenance", "Can view maintenance"),
            ("manage_maintenance", "Can manage maintenance"),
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
        "accounts.User",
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
        "accounts.User",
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
        upload_to=student_document_upload_path
    )

    original_filename = models.CharField(
        max_length=255,
        blank=True,
        help_text="Filename as uploaded by the user; storage name is randomised."
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    verified_by = models.ForeignKey(
        "accounts.User",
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
        "accounts.User",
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
        "accounts.User",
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
        "accounts.User",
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


class Residence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    borough = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class AccommodationUnit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    residence = models.ForeignKey(
        Residence,
        on_delete=models.CASCADE,
        related_name="units",
    )
    name = models.CharField(max_length=100)
    accommodation_type = models.CharField(max_length=100)
    is_available = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["residence", "name"],
                name="unique_unit_per_residence",
            )
        ]

    def __str__(self):
        return f"{self.residence.name} - {self.name}"


class AccommodationApplication(models.Model):
    class Status(models.TextChoices):
        INCOMPLETE = "INCOMPLETE", "Incomplete"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        WAIT_LISTED = "WAIT_LISTED", "Wait-listed"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    class AccommodationType(models.TextChoices):
        ENSUITE = "ENSUITE", "Ensuite"
        STUDIO = "STUDIO", "Studio"
        SHARED = "SHARED", "Shared room"
        FLAT = "FLAT", "Flat"
        ANY = "ANY", "Any"

    class Source(models.TextChoices):
        STUDENT_PORTAL = "STUDENT_PORTAL", "Student portal"
        RECEPTION = "RECEPTION", "Reception"
        EMAIL = "EMAIL", "Email"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    accommodation_type = models.CharField(
        max_length=20,
        choices=AccommodationType.choices,
    )
    preferred_residence = models.ForeignKey(
        Residence,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="applications",
    )
    preferred_borough = models.CharField(max_length=100, blank=True)
    arrival_date = models.DateField()
    requested_period_months = models.PositiveIntegerField()
    indicative_budget = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    preferences = models.TextField(blank=True)
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.STUDENT_PORTAL,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNDER_REVIEW,
    )
    officer_comments = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    decision_date = models.DateField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]


class ApplicationChoice(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        AccommodationApplication,
        on_delete=models.CASCADE,
        related_name="choices",
    )
    residence = models.ForeignKey(
        Residence,
        on_delete=models.PROTECT,
    )
    rank = models.PositiveIntegerField()

    class Meta:
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["application", "rank"],
                name="unique_application_choice_rank",
            ),
            models.UniqueConstraint(
                fields=["application", "residence"],
                name="unique_application_choice_residence",
            ),
        ]


class Guarantor(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.OneToOneField(
        AccommodationApplication,
        on_delete=models.CASCADE,
        related_name="guarantor",
    )
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    address = models.TextField()
    relationship = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    officer_comments = models.TextField(blank=True)
    documents = models.JSONField(default=list, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)


class AccommodationOffer(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        AccommodationApplication,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    unit = models.ForeignKey(
        AccommodationUnit,
        on_delete=models.PROTECT,
        related_name="offers",
    )
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    offer_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    unit = models.ForeignKey(
        AccommodationUnit,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    offer = models.OneToOneField(
        AccommodationOffer,
        on_delete=models.PROTECT,
        related_name="booking",
    )
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def overlaps(self, start, end):
        return self.status == self.Status.CONFIRMED and start < self.period_end and end > self.period_start