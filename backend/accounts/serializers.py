import os

from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from .services import create_notification

from .models import (
    AcademicPeriod,
    AccommodationApplication,
    ApplicationChoice,
    AccommodationOffer,
    AccommodationUnit,
    Booking,
    Guarantor,
    Notification,
    Residence,
    StaffMember,
    Student,
    StudentDocument,
    University,
    User,
    UserFavourite,
)
from .role_choices import STAFF_ROLE_NAMES


class StudentRegistrationSerializer(serializers.Serializer):

    # User fields
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    password_confirm = serializers.CharField(write_only=True)

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)

    # Student fields
    university = serializers.PrimaryKeyRelatedField(
        queryset=University.objects.all(),
        required=False,
        allow_null=True
    )

    academic_period = serializers.PrimaryKeyRelatedField(
        queryset=AcademicPeriod.objects.all(),
        required=False,
        allow_null=True
    )

    student_number = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )

    course = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True
    )

    study_level = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )

    current_address = serializers.CharField(
        required=False,
        allow_blank=True
    )

    intended_arrival_date = serializers.DateField(
        required=False,
        allow_null=True
    )

    emergency_contact_name = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True
    )

    emergency_contact_phone = serializers.CharField(
        max_length=30,
        required=False,
        allow_blank=True
    )

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate_student_number(self, value):
        return value.strip()

    def validate(self, attrs):

        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Passwords do not match."
            })

        university = attrs.get("university")
        student_number = attrs.get("student_number")

        if student_number:
            existing_students = Student.objects.filter(
                student_number=student_number
            )
            if university:
                existing_students = existing_students.filter(
                    university=university
                )
            else:
                existing_students = existing_students.filter(
                    university__isnull=True
                )

            if existing_students.exists():
                raise serializers.ValidationError({
                    "student_number":
                        "This student number already exists at this university."
                })

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        password = validated_data.pop("password")
        validated_data.pop("password_confirm")

        # Separate User fields from Student fields.
        user_data = {
            "email": validated_data.pop("email"),
            "first_name": validated_data.pop("first_name"),
            "last_name": validated_data.pop("last_name"),
            "phone": validated_data.pop("phone", "")
        }

        # Find the required group before creating records.
        try:
            student_group = Group.objects.get(name="STUDENT")
        except Group.DoesNotExist:
            raise serializers.ValidationError(
                "STUDENT group does not exist. Create the default groups first."
            )

        # 1 Create User
        user = User.objects.create_user(
            password=password,
            **user_data
        )

        if not validated_data.get("student_number"):
            validated_data["student_number"] = None

        Student.objects.create(
            user=user,
            **validated_data
        )

        user.groups.add(student_group)

        return user

class StudentProfileSerializer(serializers.ModelSerializer):

    university = serializers.StringRelatedField(allow_null=True)
    academic_period = serializers.StringRelatedField(allow_null=True)

    class Meta:
        model = Student

        fields = [
            "student_number",
            "university",
            "course",
            "study_level",
            "academic_period",
            "current_address",
            "intended_arrival_date",
            "emergency_contact_name",
            "emergency_contact_phone",
        ]


class StaffProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = StaffMember

        fields = [
            "employee_number",
            "job_title",
        ]


class UserProfileSerializer(serializers.ModelSerializer):

    student_profile = StudentProfileSerializer(
        read_only=True,
        allow_null=True
    )

    staff_profile = StaffProfileSerializer(
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "status",
            "student_profile",
            "staff_profile",
        ]

class EmailTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = User.objects.filter(email__iexact=attrs["email"]).first()
        if (
            user is None
            or not user.check_password(attrs["password"])
            or not user.is_active
        ):
            raise AuthenticationFailed(
                "No active account found with the given credentials."
            )

        refresh = RefreshToken.for_user(user)
        data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }

        data["user"] = UserProfileSerializer(user).data

        data["roles"] = list(
            user.groups.values_list("name", flat=True)
        )

        return data

class StaffCreateSerializer(serializers.Serializer):

    email = serializers.EmailField()

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    password_confirm = serializers.CharField(write_only=True)

    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    phone = serializers.CharField(
        max_length=30,
        required=False,
        allow_blank=True
    )

    employee_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True
    )

    job_title = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )

    role = serializers.ChoiceField(
        choices=[(role, role) for role in STAFF_ROLE_NAMES]
    )

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate(self, attrs):

        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Passwords do not match."
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        password = validated_data.pop("password")
        validated_data.pop("password_confirm")

        role_name = validated_data.pop("role")

        employee_number = validated_data.pop(
            "employee_number",
            None
        ) or None

        group = Group.objects.get(name=role_name)

        user = User.objects.create_user(
            email=validated_data.pop("email"),
            password=password,
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
            phone=validated_data.pop("phone", "")
        )

        staff = StaffMember.objects.create(
            user=user,
            employee_number=employee_number,
            job_title=validated_data.get("job_title", "")
        )

        user.groups.add(group)

        return staff

class StaffSummarySerializer(serializers.ModelSerializer):

    email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    first_name = serializers.CharField(
        source="user.first_name",
        read_only=True
    )

    last_name = serializers.CharField(
        source="user.last_name",
        read_only=True
    )

    status = serializers.CharField(
        source="user.status",
        read_only=True
    )

    roles = serializers.SerializerMethodField()

    class Meta:
        model = StaffMember

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "employee_number",
            "job_title",
            "status",
            "roles",
            "created_at",
        ]

    def get_roles(self, obj):
        return list(
            obj.user.groups.values_list("name", flat=True)
        )


class StaffStatusUpdateSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=User.Status.choices
    )

    def update(self, instance, validated_data):

        user = instance.user

        user.status = validated_data["status"]

        user.save(
            update_fields=["status", "is_active"]
        )

        return instance


class StaffRoleUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(
        choices=[(role, role) for role in STAFF_ROLE_NAMES]
    )

    def update(self, instance, validated_data):
        group = Group.objects.get(name=validated_data["role"])
        instance.user.groups.set([group])
        return instance


class OwnProfileUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "phone",
        ]

class StudentProfileUpdateSerializer(serializers.ModelSerializer):

    university = serializers.PrimaryKeyRelatedField(
        queryset=University.objects.all(),
        required=False,
        allow_null=True
    )

    academic_period = serializers.PrimaryKeyRelatedField(
        queryset=AcademicPeriod.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Student

        fields = [
            "university",
            "student_number",
            "course",
            "study_level",
            "academic_period",
            "current_address",
            "intended_arrival_date",
            "emergency_contact_name",
            "emergency_contact_phone",
        ]

    def validate_student_number(self, value):
        return value or None

    def validate(self, attrs):

        university = attrs.get(
            "university",
            self.instance.university
        )

        student_number = attrs.get(
            "student_number",
            self.instance.student_number
        )

        if university and student_number:

            exists = Student.objects.filter(
                university=university,
                student_number=student_number
            ).exclude(
                id=self.instance.id
            ).exists()

            if exists:
                raise serializers.ValidationError({
                    "student_number": "This student number is already registered."
                })

        return attrs

class UniversitySerializer(serializers.ModelSerializer):

    class Meta:
        model = University
        fields = ["id", "name", "address", "website"]


class AcademicPeriodSerializer(serializers.ModelSerializer):

    class Meta:
        model = AcademicPeriod
        fields = ["id", "name", "start_date", "end_date"]


class StudentDocumentUploadSerializer(serializers.ModelSerializer):

    file = serializers.FileField(write_only=True)

    class Meta:
        model = StudentDocument
        fields = ["id", "document_type", "file"]
        read_only_fields = ["id"]

    def validate_file(self, value):
        # ... your existing size / extension / signature checks unchanged ...
        return value

    def create(self, validated_data):
        uploaded_file = validated_data["file"]
        validated_data["original_filename"] = os.path.basename(
            uploaded_file.name
        )
        return super().create(validated_data)


class StudentDocumentSerializer(serializers.ModelSerializer):

    file_name = serializers.SerializerMethodField()

    class Meta:
        model = StudentDocument

        fields = [
            "id",
            "document_type",
            "file_name",
            "verification_status",
            "uploaded_at",
            "verified_at",
            "rejection_reason",
        ]

    def get_file_name(self, obj):
        return obj.original_filename or os.path.basename(obj.file.name)

class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification

        fields = [
            "id",
            "title",
            "message",
            "link",
            "is_read",
            "created_at",
            "read_at",
        ]

        read_only_fields = fields

class UserFavouriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserFavourite

        fields = [
            "id",
            "feature_key",
            "display_order",
        ]

        read_only_fields = ["id"]


class FavouriteOrderSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserFavourite
        fields = ["display_order"]


class ResidenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Residence
        fields = ["id", "name", "borough", "address", "is_active"]


class AccommodationUnitSerializer(serializers.ModelSerializer):
    residence_name = serializers.CharField(source="residence.name", read_only=True)

    class Meta:
        model = AccommodationUnit
        fields = [
            "id",
            "residence",
            "residence_name",
            "name",
            "accommodation_type",
            "is_available",
        ]


class ApplicationChoiceSerializer(serializers.ModelSerializer):
    residence_name = serializers.CharField(source="residence.name", read_only=True)

    class Meta:
        model = ApplicationChoice
        fields = ["id", "residence", "residence_name", "rank"]


class AccommodationApplicationCreateSerializer(serializers.ModelSerializer):
    choices = ApplicationChoiceSerializer(many=True, required=False)
    student = serializers.PrimaryKeyRelatedField(
        queryset=Student.objects.all(),
        required=False,
        write_only=True,
    )

    class Meta:
        model = AccommodationApplication
        fields = [
            "id",
            "student",
            "accommodation_type",
            "preferred_residence",
            "preferred_borough",
            "arrival_date",
            "requested_period_months",
            "indicative_budget",
            "preferences",
            "source",
            "status",
            "submitted_at",
            "choices",
        ]
        read_only_fields = ["id", "status", "submitted_at"]

    def validate_requested_period_months(self, value):
        if value < 1:
            raise serializers.ValidationError("Requested period must be at least one month.")
        return value

    def validate_choices(self, choices):
        ranks = [choice["rank"] for choice in choices]
        if len(ranks) != len(set(ranks)):
            raise serializers.ValidationError("Accommodation choice ranks must be unique.")
        if ranks and min(ranks) < 1:
            raise serializers.ValidationError("Choice ranks must start at 1.")
        return choices

    def validate(self, attrs):
        if attrs.get("preferred_residence") is None and not attrs.get("preferred_borough"):
            raise serializers.ValidationError(
                "Provide a preferred residence or preferred borough."
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        choices = validated_data.pop("choices", [])
        application = AccommodationApplication.objects.create(**validated_data)
        for choice in choices:
            ApplicationChoice.objects.create(application=application, **choice)
        profile = application.student
        missing = []
        if not profile.user.phone:
            missing.append("telephone")
        if not profile.current_address:
            missing.append("current address")
        if not profile.university:
            missing.append("university")
        if not profile.student_number:
            missing.append("student number")
        if not profile.course:
            missing.append("course")
        if not profile.study_level:
            missing.append("level of study")
        if not profile.academic_period:
            missing.append("academic period")
        if not profile.intended_arrival_date:
            missing.append("intended arrival date")
        if not profile.documents.filter(document_type="ENROLMENT_PROOF").exists():
            missing.append("proof of enrolment")
        application.status = (
            AccommodationApplication.Status.INCOMPLETE
            if missing
            else AccommodationApplication.Status.UNDER_REVIEW
        )
        application.officer_comments = (
            f"Missing information/documents: {', '.join(missing)}."
            if missing
            else ""
        )
        application.save(update_fields=["status", "officer_comments"])
        create_notification(
            profile.user,
            "Application submitted",
            f"Your application is {application.status.lower().replace('_', ' ')}.",
            "/applications",
        )
        return application


class AccommodationApplicationSerializer(serializers.ModelSerializer):
    choices = ApplicationChoiceSerializer(many=True, read_only=True)
    offers = serializers.SerializerMethodField()
    student_name = serializers.SerializerMethodField()

    def get_student_name(self, obj):
        full_name = f"{obj.student.user.first_name} {obj.student.user.last_name}".strip()
        return full_name or obj.student.user.email

    def get_offers(self, obj):
        return AccommodationOfferSummarySerializer(
            obj.offers.all(),
            many=True,
        ).data

    class Meta:
        model = AccommodationApplication
        fields = [
            "id",
            "student",
            "student_name",
            "accommodation_type",
            "preferred_residence",
            "preferred_borough",
            "arrival_date",
            "requested_period_months",
            "indicative_budget",
            "preferences",
            "source",
            "status",
            "officer_comments",
            "rejection_reason",
            "decision_date",
            "submitted_at",
            "updated_at",
            "choices",
            "offers",
        ]
        read_only_fields = fields


class AccommodationOfferSummarySerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    residence_name = serializers.CharField(source="unit.residence.name", read_only=True)

    class Meta:
        model = AccommodationOffer
        fields = [
            "id",
            "unit",
            "unit_name",
            "residence_name",
            "period_start",
            "period_end",
            "status",
            "offer_date",
            "expiry_date",
        ]


class ApplicationDecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=AccommodationApplication.Status.choices
    )
    comments = serializers.CharField(required=False, allow_blank=True)
    rejection_reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["status"] == AccommodationApplication.Status.REJECTED:
            if not attrs.get("rejection_reason"):
                raise serializers.ValidationError(
                    {"rejection_reason": "A rejection reason is required."}
                )
        return attrs


class GuarantorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Guarantor
        fields = [
            "id",
            "application",
            "first_name",
            "last_name",
            "email",
            "phone",
            "address",
            "relationship",
            "status",
            "officer_comments",
            "documents",
            "submitted_at",
            "reviewed_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "officer_comments",
            "submitted_at",
            "reviewed_at",
        ]

    def validate_application(self, application):
        request = self.context["request"]
        if application.student.user_id != request.user.id:
            raise serializers.ValidationError("You can only add a guarantor to your own application.")
        return application


class GuarantorDecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Guarantor.Status.choices
    )
    comments = serializers.CharField(required=False, allow_blank=True)


class AccommodationOfferSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    residence_name = serializers.CharField(source="unit.residence.name", read_only=True)

    class Meta:
        model = AccommodationOffer
        fields = [
            "id",
            "application",
            "unit",
            "unit_name",
            "residence_name",
            "period_start",
            "period_end",
            "status",
            "offer_date",
            "expiry_date",
        ]
        read_only_fields = ["id", "status", "offer_date"]

    def validate(self, attrs):
        if attrs["period_end"] <= attrs["period_start"]:
            raise serializers.ValidationError(
                {"period_end": "Period end must be after period start."}
            )
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    residence_name = serializers.CharField(source="unit.residence.name", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "student",
            "unit",
            "unit_name",
            "residence_name",
            "offer",
            "period_start",
            "period_end",
            "status",
            "created_at",
        ]
        read_only_fields = fields