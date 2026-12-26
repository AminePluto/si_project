import tempfile
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    StaffMember,
    Student,
    StudentDocument,
    University,
    User,
)
from .serializers import StudentRegistrationSerializer


class AccountsAPITests(TestCase):
    def setUp(self):
        for name in (
            "STUDENT",
            "ACCOMMODATION_OFFICER",
            "ADMIN",
        ):
            Group.objects.create(name=name)

        self.university = University.objects.create(name="Test University")

    def create_user(self, email, groups=(), **extra_fields):
        user = User.objects.create_user(
            email=email,
            password="T3st-Password!78",
            **extra_fields,
        )
        user.groups.add(*Group.objects.filter(name__in=groups))
        return user

    def authenticated_client(self, user):
        refresh = RefreshToken.for_user(user)
        client = APIClient()
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}"
        )
        return client

    def upload_document(self, client):
        return client.post(
            reverse("my-student-documents"),
            {
                "document_type": "IDENTITY_DOCUMENT",
                "file": SimpleUploadedFile(
                    "identity.pdf",
                    b"%PDF-1.4\nstudent document",
                    content_type="application/pdf",
                ),
            },
            format="multipart",
        )

    def test_registration_creates_user_student_and_student_group(self):
        payload = {
            "email": "new.student@example.com",
            "password": "9!KzvB3qLx7#",
            "password_confirm": "9!KzvB3qLx7#",
            "first_name": "New",
            "last_name": "Student",
            "student_number": "STU-001",
            "university": str(self.university.pk),
        }

        response = APIClient().post(
            reverse("student-register"),
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email=payload["email"])
        student = Student.objects.get(user=user)
        self.assertEqual(student.student_number, payload["student_number"])
        self.assertTrue(user.groups.filter(name="STUDENT").exists())

    def test_registration_rolls_back_if_student_creation_fails(self):
        payload = {
            "email": "rolled.back@example.com",
            "password": "9!KzvB3qLx7#",
            "password_confirm": "9!KzvB3qLx7#",
            "first_name": "Rolled",
            "last_name": "Back",
        }
        serializer = StudentRegistrationSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with patch.object(Student, "save", side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                serializer.save()

        self.assertFalse(User.objects.filter(email=payload["email"]).exists())

    def test_registration_rejects_duplicate_email_and_student_number(self):
        user = self.create_user("existing@example.com", groups=("STUDENT",))
        Student.objects.create(
            user=user,
            university=self.university,
            student_number="STU-002",
        )

        duplicate_email = APIClient().post(
            reverse("student-register"),
            {
                "email": "existing@example.com",
                "password": "9!KzvB3qLx7#",
                "password_confirm": "9!KzvB3qLx7#",
                "first_name": "Duplicate",
                "last_name": "Email",
            },
            format="json",
        )
        duplicate_number = APIClient().post(
            reverse("student-register"),
            {
                "email": "different@example.com",
                "password": "9!KzvB3qLx7#",
                "password_confirm": "9!KzvB3qLx7#",
                "first_name": "Duplicate",
                "last_name": "Number",
                "student_number": "STU-002",
                "university": str(self.university.pk),
            },
            format="json",
        )

        self.assertEqual(duplicate_email.status_code, 400)
        self.assertEqual(duplicate_number.status_code, 400)
        self.assertFalse(User.objects.filter(email="different@example.com").exists())

    def test_student_can_upload_and_list_own_documents_and_not_download_others(self):
        student_user = self.create_user(
            "student@example.com",
            groups=("STUDENT",),
        )
        student = Student.objects.create(user=student_user)
        other_user = self.create_user(
            "other.student@example.com",
            groups=("STUDENT",),
        )
        other_student = Student.objects.create(user=other_user)
        client = self.authenticated_client(student_user)
        other_client = self.authenticated_client(other_user)

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                upload_response = self.upload_document(client)
                other_upload = self.upload_document(other_client)

                self.assertEqual(upload_response.status_code, 201)
                self.assertEqual(other_upload.status_code, 201)
                own_list = client.get(reverse("my-student-documents"))
                self.assertEqual(own_list.status_code, 200)
                self.assertEqual(len(own_list.data), 1)
                self.assertEqual(
                    own_list.data[0]["id"],
                    upload_response.data["id"],
                )
                self.assertTrue(
                    StudentDocument.objects.filter(
                        student=student,
                        id=upload_response.data["id"],
                    ).exists()
                )

                download_response = client.get(
                    reverse(
                        "student-document-download",
                        kwargs={"document_id": other_upload.data["id"]},
                    )
                )
                self.assertEqual(download_response.status_code, 403)

    def test_staff_cannot_upload_student_documents(self):
        user = self.create_user(
            "staff@example.com",
            groups=("ACCOMMODATION_OFFICER",),
        )
        StaffMember.objects.create(user=user)

        response = self.upload_document(self.authenticated_client(user))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"],
            "This operation requires a student account.",
        )

    def test_administrator_cannot_upload_student_documents(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="T3st-Password!78",
        )

        response = self.upload_document(self.authenticated_client(user))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"],
            "This operation requires a student account.",
        )

    def test_student_without_profile_gets_repair_message(self):
        user = self.create_user(
            "missing.profile@example.com",
            groups=("STUDENT",),
        )

        response = self.upload_document(self.authenticated_client(user))

        self.assertEqual(response.status_code, 403)
        self.assertIn("missing its Student profile", response.data["detail"])

    def test_repair_command_requires_student_role_and_explicit_confirmation(self):
        user = self.create_user(
            "repairable.student@example.com",
            groups=("STUDENT",),
        )
        output = StringIO()

        call_command(
            "repair_student_profile",
            str(user.pk),
            confirm_genuine_student=True,
            university_id=str(self.university.pk),
            student_number="STU-RECOVERED",
            stdout=output,
        )

        self.assertTrue(
            Student.objects.filter(
                user=user,
                university=self.university,
                student_number="STU-RECOVERED",
            ).exists()
        )
        self.assertTrue(user.groups.filter(name="STUDENT").exists())

    def test_unauthenticated_document_requests_receive_401(self):
        client = APIClient()

        self.assertEqual(
            client.get(reverse("my-student-documents")).status_code,
            401,
        )
        self.assertEqual(
            self.upload_document(client).status_code,
            401,
        )
        self.assertEqual(
            client.get(reverse("my-student-profile")).status_code,
            401,
        )

    def test_profile_endpoints_return_the_authenticated_users_profile(self):
        user = self.create_user(
            "profile@example.com",
            groups=("STUDENT",),
        )
        student = Student.objects.create(
            user=user,
            student_number="STU-PROFILE",
        )
        client = self.authenticated_client(user)

        profile = client.get(reverse("my-profile"))
        student_profile = client.get(reverse("my-student-profile"))

        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["email"], user.email)
        self.assertEqual(profile.data["student_profile"]["student_number"], student.student_number)
        self.assertEqual(student_profile.status_code, 200)
        self.assertEqual(student_profile.data["student_number"], student.student_number)
