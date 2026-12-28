import os

from django.db import transaction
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
    AccommodationApplication,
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
    UserFavourite,
)
from .permissions import HasDjangoPermission
from .role_choices import STAFF_ROLE_NAMES
from .services import create_notification, record_audit
from .serializers import (
    AccommodationApplicationCreateSerializer,
    AccommodationApplicationSerializer,
    AccommodationOfferSerializer,
    AccommodationUnitSerializer,
    ApplicationDecisionSerializer,
    BookingSerializer,
    EmailTokenObtainPairSerializer,
    FavouriteOrderSerializer,
    GuarantorDecisionSerializer,
    GuarantorSerializer,
    NotificationSerializer,
    OwnProfileUpdateSerializer,
    ResidenceSerializer,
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


class ResidenceListView(generics.ListAPIView):
    queryset = Residence.objects.filter(is_active=True).order_by("name")
    serializer_class = ResidenceSerializer
    permission_classes = [AllowAny]


class AccommodationUnitListView(generics.ListAPIView):
    queryset = AccommodationUnit.objects.filter(is_available=True).select_related("residence").order_by("residence__name", "name")
    serializer_class = AccommodationUnitSerializer
    permission_classes = [IsAuthenticated]


class MyApplicationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = get_student_profile_for_user(request.user)
        applications = AccommodationApplication.objects.filter(student=student).prefetch_related(
            "choices",
            "offers__unit__residence",
        )
        return Response(AccommodationApplicationSerializer(applications, many=True).data)

    def post(self, request):
        student = get_student_profile_for_user(request.user)
        data = request.data.copy()
        data["student"] = str(student.id)
        data["source"] = AccommodationApplication.Source.STUDENT_PORTAL
        serializer = AccommodationApplicationCreateSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        return Response(
            AccommodationApplicationSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class ApplicationListView(APIView):
    permission_classes = [IsAuthenticated, HasDjangoPermission]
    required_permission = "accounts.view_applications"

    def get(self, request):
        applications = AccommodationApplication.objects.select_related(
            "student", "student__user", "preferred_residence"
        ).prefetch_related("choices", "offers__unit__residence")
        source = request.query_params.get("source")
        status_filter = request.query_params.get("status")
        if source:
            applications = applications.filter(source=source)
        if status_filter:
            applications = applications.filter(status=status_filter)
        return Response(AccommodationApplicationSerializer(applications, many=True).data)

    def post(self, request):
        if not request.user.has_perm("accounts.process_applications"):
            raise PermissionDenied("You do not have permission to record applications.")
        data = request.data.copy()
        if not data.get("student"):
            return Response(
                {"student": "A student profile UUID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data["source"] = data.get("source") or AccommodationApplication.Source.RECEPTION
        serializer = AccommodationApplicationCreateSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        record_audit(
            request.user,
            "APPLICATION_RECORDED",
            "AccommodationApplication",
            application.id,
        )
        return Response(
            AccommodationApplicationSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application = get_object_or_404(
            AccommodationApplication.objects.select_related("student", "student__user").prefetch_related(
                "choices",
                "offers__unit__residence",
            ),
            id=application_id,
        )
        if application.student.user_id != request.user.id and not request.user.has_perm("accounts.view_applications"):
            raise PermissionDenied("You cannot view this application.")
        return Response(AccommodationApplicationSerializer(application).data)


class ApplicationDecisionView(APIView):
    permission_classes = [IsAuthenticated, HasDjangoPermission]
    required_permission = "accounts.process_applications"

    def patch(self, request, application_id):
        application = get_object_or_404(AccommodationApplication, id=application_id)
        old_status = application.status
        serializer = ApplicationDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application.status = serializer.validated_data["status"]
        application.officer_comments = serializer.validated_data.get("comments", "")
        if application.status == AccommodationApplication.Status.REJECTED:
            application.rejection_reason = serializer.validated_data["rejection_reason"]
            application.decision_date = timezone.localdate()
        elif old_status == AccommodationApplication.Status.REJECTED:
            application.rejection_reason = ""
            application.decision_date = None
        application.save()
        record_audit(
            request.user,
            "APPLICATION_STATUS_CHANGED",
            "AccommodationApplication",
            application.id,
            {"status": old_status},
            {"status": application.status},
        )
        create_notification(
            application.student.user,
            "Application status updated",
            f"Your application status is now {application.status.lower().replace('_', ' ')}.",
            "/applications",
        )
        return Response(AccommodationApplicationSerializer(application).data)


class ApplicationGuarantorView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application = get_object_or_404(AccommodationApplication, id=application_id)
        if application.student.user_id != request.user.id and not request.user.has_perm("accounts.view_applications"):
            raise PermissionDenied("You cannot view this guarantor.")
        guarantor = getattr(application, "guarantor", None)
        return Response(GuarantorSerializer(guarantor).data if guarantor else None)

    def post(self, request, application_id):
        application = get_object_or_404(AccommodationApplication, id=application_id)
        if application.student.user_id != request.user.id:
            raise PermissionDenied("You can only add a guarantor to your own application.")
        if hasattr(application, "guarantor"):
            return Response(
                {"detail": "A guarantor has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = request.data.copy()
        data["application"] = str(application.id)
        serializer = GuarantorSerializer(
            data=data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        guarantor = serializer.save(application=application)
        return Response(GuarantorSerializer(guarantor).data, status=status.HTTP_201_CREATED)


class GuarantorDecisionView(APIView):
    permission_classes = [IsAuthenticated, HasDjangoPermission]
    required_permission = "accounts.process_applications"

    def patch(self, request, guarantor_id):
        guarantor = get_object_or_404(Guarantor, id=guarantor_id)
        serializer = GuarantorDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        guarantor.status = serializer.validated_data["status"]
        guarantor.officer_comments = serializer.validated_data.get("comments", "")
        guarantor.reviewed_at = timezone.now()
        guarantor.save()
        create_notification(
            guarantor.application.student.user,
            "Guarantor status updated",
            f"The guarantor file is now {guarantor.status.lower().replace('_', ' ')}.",
            "/applications",
        )
        return Response(GuarantorSerializer(guarantor).data)


class ApplicationOfferView(APIView):
    permission_classes = [IsAuthenticated, HasDjangoPermission]
    required_permission = "accounts.manage_bookings"

    def post(self, request, application_id):
        application = get_object_or_404(AccommodationApplication, id=application_id)
        if application.status != AccommodationApplication.Status.ACCEPTED:
            return Response(
                {"detail": "An offer can only be created for an accepted application."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = request.data.copy()
        data["application"] = str(application.id)
        serializer = AccommodationOfferSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        offer = serializer.save()
        create_notification(
            application.student.user,
            "Accommodation offer",
            "A new accommodation offer is available for your application.",
            "/applications",
        )
        return Response(AccommodationOfferSerializer(offer).data, status=status.HTTP_201_CREATED)


class OfferAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, offer_id):
        offer = get_object_or_404(
            AccommodationOffer.objects.select_related("application", "application__student", "unit"),
            id=offer_id,
        )
        if offer.application.student.user_id != request.user.id:
            raise PermissionDenied("You can only accept your own offer.")
        if offer.status != AccommodationOffer.Status.PENDING:
            return Response(
                {"detail": "This offer is no longer pending."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if offer.expiry_date and timezone.localdate() > offer.expiry_date:
            offer.status = AccommodationOffer.Status.EXPIRED
            offer.save(update_fields=["status"])
            return Response(
                {"detail": "This offer has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        incompatible = Booking.objects.filter(
            student=offer.application.student,
            status=Booking.Status.CONFIRMED,
        )
        for booking in incompatible:
            if booking.period_start < offer.period_end and offer.period_start < booking.period_end:
                return Response(
                    {"detail": "You already hold a confirmed overlapping booking."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        unit_incompatible = Booking.objects.filter(
            unit=offer.unit,
            status=Booking.Status.CONFIRMED,
        )
        for booking in unit_incompatible:
            if booking.period_start < offer.period_end and offer.period_start < booking.period_end:
                return Response(
                    {"detail": "This accommodation unit is already booked for the requested period."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        offer.status = AccommodationOffer.Status.ACCEPTED
        offer.save(update_fields=["status"])
        booking = Booking.objects.create(
            student=offer.application.student,
            unit=offer.unit,
            offer=offer,
            period_start=offer.period_start,
            period_end=offer.period_end,
        )
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class MyBookingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = get_student_profile_for_user(request.user)
        bookings = Booking.objects.filter(student=student).select_related("unit", "unit__residence", "offer")
        return Response(BookingSerializer(bookings, many=True).data)