from django.urls import path


from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AcademicPeriodListView,
    ApplicationManagementView,
    EmailTokenObtainPairView,
    FavouriteDetailView,
    MarkAllNotificationsReadView,
    MyFavouritesView,
    MyNotificationsView,
    MyProfileView,
    MyStudentDocumentsView,
    MyStudentProfileView,
    NotificationReadView,
    StaffManagementView,
    StaffRoleUpdateView,
    StaffStatusUpdateView,
    StudentDocumentDownloadView,
    StudentRegistrationView,
    UniversityListView,
)


urlpatterns = [
    path(
        "register/",
        StudentRegistrationView.as_view(),
        name="student-register"
    ),

    path(
        "token/",
        EmailTokenObtainPairView.as_view(),
        name="token-obtain-pair"
    ),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh"
    ),

    path(
        "me/",
        MyProfileView.as_view(),
        name="my-profile"
    ),

    path(
        "applications/manage/",
        ApplicationManagementView.as_view(),
        name="application-management"
    ),

    path(
        "staff/",
        StaffManagementView.as_view(),
        name="staff-management"
    ),

    path(
        "staff/<uuid:staff_id>/role/",
        StaffRoleUpdateView.as_view(),
        name="staff-role-update"
    ),

    path(
        "staff/<uuid:staff_id>/status/",
        StaffStatusUpdateView.as_view(),
        name="staff-status-update"
    ),

    path(
        "me/student-profile/",
        MyStudentProfileView.as_view(),
        name="my-student-profile"
    ),

    path(
        "universities/",
        UniversityListView.as_view(),
        name="university-list"
    ),

    path(
        "academic-periods/",
        AcademicPeriodListView.as_view(),
        name="academic-period-list"
    ),

    path(
        "me/documents/",
        MyStudentDocumentsView.as_view(),
        name="my-student-documents"
    ),

    path(
        "documents/<uuid:document_id>/download/",
        StudentDocumentDownloadView.as_view(),
        name="student-document-download"
    ),

    path(
        "me/notifications/",
        MyNotificationsView.as_view(),
        name="my-notifications"
    ),

    path(
        "me/notifications/<uuid:notification_id>/read/",
        NotificationReadView.as_view(),
        name="notification-read"
    ),

    path(
        "me/notifications/read-all/",
        MarkAllNotificationsReadView.as_view(),
        name="notifications-read-all"
    ),

    path(
        "me/favourites/",
        MyFavouritesView.as_view(),
        name="my-favourites"
    ),

    path(
        "me/favourites/<uuid:favourite_id>/",
        FavouriteDetailView.as_view(),
        name="favourite-detail"
    ),

    path(
        "documents/",
        MyStudentDocumentsView.as_view(),
        name="student-documents",
    ),
    path(
        "documents/<uuid:document_id>/download/",
        StudentDocumentDownloadView.as_view(),
        name="student-document-download",
    ),
]