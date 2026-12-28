from django.contrib import admin

# Register your models here.
from django.contrib import admin

from .models import (
    AccommodationApplication,
    AccommodationOffer,
    AccommodationUnit,
    ApplicationChoice,
    Booking,
    Guarantor,
    Residence,
    User,
    Student,
    StaffMember,
    University,
    AcademicPeriod,
    StudentDocument,
    Notification,
    UserFavourite,
    AuditLog,
)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):

    list_display = (
        "email",
        "first_name",
        "last_name",
        "status",
        "is_staff",
        "is_superuser",
    )

    list_filter = (
        "status",
        "is_staff",
        "is_superuser",
        "groups",
    )

    search_fields = (
        "email",
        "first_name",
        "last_name",
    )

    readonly_fields = (
        "password",
        "last_login",
        "date_joined",
    )

    filter_horizontal = (
        "groups",
        "user_permissions",
    )

    fields = (
        "email",
        "password",
        "first_name",
        "last_name",
        "phone",
        "status",
        "is_staff",
        "is_superuser",
        "groups",
        "user_permissions",
        "last_login",
        "date_joined",
    )


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "university",
        "student_number",
        "course",
    )

    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "student_number",
    )

    list_filter = (
        "university",
        "study_level",
    )


@admin.register(StaffMember)
class StaffMemberAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "employee_number",
        "job_title",
    )

    search_fields = (
        "user__email",
        "employee_number",
    )


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):

    list_display = ("name", "website")

    search_fields = ("name",)


@admin.register(AcademicPeriod)
class AcademicPeriodAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "start_date",
        "end_date",
    )


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "document_type",
        "verification_status",
        "uploaded_at",
    )

    list_filter = (
        "document_type",
        "verification_status",
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "title",
        "is_read",
        "created_at",
    )

    list_filter = ("is_read",)


@admin.register(UserFavourite)
class UserFavouriteAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "feature_key",
        "display_order",
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "action",
        "entity_type",
        "created_at",
    )

    readonly_fields = (
        "user",
        "action",
        "entity_type",
        "entity_id",
        "old_values",
        "new_values",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Residence)
admin.site.register(AccommodationUnit)
admin.site.register(AccommodationApplication)
admin.site.register(ApplicationChoice)
admin.site.register(Guarantor)
admin.site.register(AccommodationOffer)
admin.site.register(Booking)