import os

from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    AcademicPeriod,
    Notification,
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

        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Maximum file size is 5 MB."
            )

        extension = os.path.splitext(value.name)[1].lower()

        allowed = [".pdf", ".jpg", ".jpeg", ".png"]

        if extension not in allowed:
            raise serializers.ValidationError(
                "Only PDF, JPG and PNG files are allowed."
            )

        header = value.read(12)
        value.seek(0)

        valid_signatures = {
            ".pdf": header.startswith(b"%PDF-"),
            ".jpg": header.startswith(b"\xff\xd8\xff"),
            ".jpeg": header.startswith(b"\xff\xd8\xff"),
            ".png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        }

        if not valid_signatures[extension]:
            raise serializers.ValidationError(
                "The file content does not match its extension."
            )

        return value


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
        return os.path.basename(obj.file.name)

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