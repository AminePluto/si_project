import os

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    AcademicPeriod,
    Notification,
    StaffMember,
    Student,
    StudentDocument,
    University,
    UserFavourite,
)
from .permissions import HasDjangoPermission
from .role_choices import STAFF_ROLE_NAMES
from .serializers import (
    EmailTokenObtainPairSerializer,
    FavouriteOrderSerializer,
    NotificationSerializer,
    OwnProfileUpdateSerializer,
    StudentDocumentSerializer,
    StudentDocumentUploadSerializer,
    StudentProfileUpdateSerializer,
    StudentRegistrationSerializer,
    StaffCreateSerializer,
    StaffRoleUpdateSerializer,
    StaffStatusUpdateSerializer,
    StaffSummarySerializer,
    UniversitySerializer,
    AcademicPeriodSerializer,
    UserFavouriteSerializer,
    UserProfileSerializer,
)


def get_student_profile_for_user(user):
    has_staff_role = user.groups.filter(
        name__in=("ADMIN", *STAFF_ROLE_NAMES)
    ).exists()
    has_staff_profile = StaffMember.objects.filter(user=user).exists()

    if (
            user.is_staff
            or user.is_superuser
            or has_staff_role
            or has_staff_profile
            or not user.groups.filter(name="STUDENT").exists()
    ):
        raise PermissionDenied(
            "This operation requires a student account."
        )

    student, created = Student.objects.get_or_create(user=user)
    if created:
        # Optional: log the repair so an admin can see it happened.
        import logging
        logging.getLogger(__name__).warning(
            "Auto-created missing Student profile for user %s", user.email
        )
    return student


class StudentRegistrationView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = StudentRegistrationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        response_serializer = UserProfileSerializer(user)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )


class EmailTokenObtainPairView(TokenObtainPairView):

    serializer_class = EmailTokenObtainPairSerializer




class MyProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserProfileSerializer(request.user)

        return Response(serializer.data)

    def patch(self, request):

        serializer = OwnProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            UserProfileSerializer(request.user).data
        )


class ApplicationManagementView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasDjangoPermission
    ]

    required_permission = "accounts.process_applications"

    def get(self, request):

        return Response({
            "message": "You can manage applications."
        })


class StaffManagementView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasDjangoPermission
    ]

    required_permission = "accounts.manage_staff"

    def get(self, request):

        staff_members = (
            StaffMember.objects
            .select_related("user")
            .prefetch_related("user__groups")
        )

        serializer = StaffSummarySerializer(
            staff_members,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        serializer = StaffCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        staff = serializer.save()

        return Response(
            StaffSummarySerializer(staff).data,
            status=status.HTTP_201_CREATED
        )
class StaffRoleUpdateView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasDjangoPermission
    ]

    required_permission = "accounts.manage_staff"

    def patch(self, request, staff_id):

        staff = get_object_or_404(
            StaffMember.objects.select_related("user"),
            id=staff_id
        )

        if staff.user.is_superuser:
            return Response(
                {"detail": "Superuser accounts cannot be modified here."},
                status=status.HTTP_403_FORBIDDEN
            )

        if staff.user_id == request.user.id:
            return Response(
                {"detail": "You cannot change your own role."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = StaffRoleUpdateSerializer(
            staff,
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            StaffSummarySerializer(staff).data
        )
class StaffStatusUpdateView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasDjangoPermission
    ]

    required_permission = "accounts.manage_staff"

    def patch(self, request, staff_id):

        staff = get_object_or_404(
            StaffMember.objects.select_related("user"),
            id=staff_id
        )

        if staff.user.is_superuser:
            return Response(
                {"detail": "Superuser accounts cannot be modified here."},
                status=status.HTTP_403_FORBIDDEN
            )

        if staff.user_id == request.user.id:
            return Response(
                {"detail": "You cannot change your own account status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = StaffStatusUpdateSerializer(
            staff,
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            StaffSummarySerializer(staff).data
        )


class MyStudentProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = get_student_profile_for_user(request.user)

        serializer = StudentProfileUpdateSerializer(student)

        return Response(serializer.data)

    def patch(self, request):
        student = get_student_profile_for_user(request.user)

        serializer = StudentProfileUpdateSerializer(
            student,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

class UniversityListView(generics.ListAPIView):

    queryset = University.objects.all().order_by("name")
    serializer_class = UniversitySerializer
    permission_classes = [AllowAny]


class AcademicPeriodListView(generics.ListAPIView):

    queryset = AcademicPeriod.objects.all().order_by("-start_date")
    serializer_class = AcademicPeriodSerializer
    permission_classes = [AllowAny]


class MyStudentDocumentsView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        student = get_student_profile_for_user(request.user)

        documents = StudentDocument.objects.filter(
            student=student
        ).order_by("-uploaded_at")

        serializer = StudentDocumentSerializer(
            documents,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):
        student = get_student_profile_for_user(request.user)

        serializer = StudentDocumentUploadSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        document = serializer.save(student=student)

        return Response(
            StudentDocumentSerializer(document).data,
            status=status.HTTP_201_CREATED
        )

class StudentDocumentDownloadView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, document_id):

        document = get_object_or_404(
            StudentDocument,
            id=document_id
        )

        is_owner = document.student.user_id == request.user.id

        can_view_students = request.user.has_perm(
            "accounts.view_students"
        )

        if not is_owner and not can_view_students:
            raise PermissionDenied(
                "You cannot access this document."
            )

        download_name = (
                document.original_filename
                or os.path.basename(document.file.name)
        )

        return FileResponse(
            document.file.open("rb"),
            as_attachment=True,
            filename=download_name,
            content_type="application/octet-stream"
        )

class MyNotificationsView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        notifications = Notification.objects.filter(
            user=request.user
        )[:50]

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

        return Response({
            "unread_count": unread_count,
            "notifications": serializer.data
        })

class NotificationReadView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, notification_id):

        notification = get_object_or_404(
            Notification,
            id=notification_id,
            user=request.user
        )

        notification.is_read = True

        notification.read_at = timezone.now()

        notification.save(
            update_fields=["is_read", "read_at"]
        )

        return Response(
            NotificationSerializer(notification).data
        )

class MarkAllNotificationsReadView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(
            is_read=True,
            read_at=timezone.now()
        )

        return Response({
            "message": "All notifications marked as read."
        })
class MyFavouritesView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        favourites = UserFavourite.objects.filter(
            user=request.user
        )

        serializer = UserFavouriteSerializer(
            favourites,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        serializer = UserFavouriteSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        favourite = serializer.save(user=request.user)

        return Response(
            UserFavouriteSerializer(favourite).data,
            status=status.HTTP_201_CREATED
        )


class FavouriteDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, favourite_id):

        favourite = get_object_or_404(
            UserFavourite,
            id=favourite_id,
            user=request.user
        )

        serializer = FavouriteOrderSerializer(
            favourite,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            UserFavouriteSerializer(favourite).data
        )

    def delete(self, request, favourite_id):

        favourite = get_object_or_404(
            UserFavourite,
            id=favourite_id,
            user=request.user
        )

        favourite.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )