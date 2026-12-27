from rest_framework import viewsets

from rest_framework.permissions import IsAuthenticated
from accounts.permissions import HasDjangoPermission
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.utils import timezone

from .models import (
    Residence,
    Building,
    Floor,
    Flat,
    AccommodationType,
    AccommodationUnit,
    UnitFacility,
    UnitStatusHistory,
    UnitUnavailability,
)

from .serializers import (
    ResidenceSerializer,
    BuildingSerializer,
    FloorSerializer,
    FlatSerializer,
    AccommodationTypeSerializer,
    AccommodationUnitSerializer,
    UnitFacilitySerializer,
    UnitStatusHistorySerializer,
    UnitUnavailabilitySerializer,
)

class ModelPermissionViewSetMixin:
    permission_classes = [IsAuthenticated, HasDjangoPermission]

    # Each ViewSet defines its own mapping.
    permission_map = {}

    def get_permissions(self):
        permission_codename = self.permission_map.get(self.action)

        if permission_codename:
            self.required_permission = f"accounts.{permission_codename}"
        else:
            self.required_permission = None

        return super().get_permissions()

class ResidenceScopedViewSetMixin:
    residence_scope_lookup = None

    def get_queryset(self):
        queryset = super().get_queryset()

        is_residence_manager = self.request.user.groups.filter(
            name="RESIDENCE_MANAGER"
        ).exists()

        if is_residence_manager:
            if self.residence_scope_lookup == "":
                return queryset.filter(manager__user=self.request.user)

            queryset = queryset.filter(
                **{
                    f"{self.residence_scope_lookup}__manager__user":
                    self.request.user
                }
            )

        return queryset

class ResidenceViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin, viewsets.ModelViewSet):
    queryset = Residence.objects.all()
    serializer_class = ResidenceSerializer

    residence_scope_lookup = ""

    permission_map = {
        "list": "view_residences",
        "retrieve": "view_residences",

        "create": "manage_residences",
        "update": "manage_residences",
        "partial_update": "manage_residences",
        "destroy": "manage_residences",
    }

class BuildingViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin, viewsets.ModelViewSet):

    queryset = Building.objects.select_related("residence")
    serializer_class = BuildingSerializer

    residence_scope_lookup = "residence"

    permission_map = {
        "list": "view_buildings",
        "retrieve": "view_buildings",
        "create": "manage_buildings",
        "update": "manage_buildings",
        "partial_update": "manage_buildings",
        "destroy": "manage_buildings",
    }

class FloorViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin, viewsets.ModelViewSet):

    queryset = Floor.objects.select_related("building")
    serializer_class = FloorSerializer

    residence_scope_lookup = "building__residence"

    permission_map = {
        "list": "view_buildings",
        "retrieve": "view_buildings",
        "create": "manage_floors",
        "update": "manage_floors",
        "partial_update": "manage_floors",
        "destroy": "manage_floors",
    }

class FlatViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin, viewsets.ModelViewSet):

    queryset = Flat.objects.select_related("floor__building")
    serializer_class = FlatSerializer

    residence_scope_lookup = "floor__building__residence"

    permission_map = {
        "list": "view_buildings",
        "retrieve": "view_buildings",
        "create": "manage_flats",
        "update": "manage_flats",
        "partial_update": "manage_flats",
        "destroy": "manage_flats",
    }

class AccommodationTypeViewSet(ModelPermissionViewSetMixin,viewsets.ModelViewSet):

    queryset = AccommodationType.objects.all()
    serializer_class = AccommodationTypeSerializer

    permission_map = {
        "list": "view_accommodation_units",
        "retrieve": "view_accommodation_units",
        "create": "manage_accommodation_types",
        "update": "manage_accommodation_types",
        "partial_update": "manage_accommodation_types",
        "destroy": "manage_accommodation_types",
    }

class AccommodationUnitViewSet(
    ModelPermissionViewSetMixin,
    ResidenceScopedViewSetMixin,
    viewsets.ModelViewSet
):
    queryset = AccommodationUnit.objects.all()
    serializer_class = AccommodationUnitSerializer

    residence_scope_lookup = "flat__floor__building__residence"

    permission_map = {
        "list": "view_accommodation_units",
        "retrieve": "view_accommodation_units",
        "create": "manage_accommodation_units",
        "update": "manage_accommodation_units",
        "partial_update": "manage_accommodation_units",
        "destroy": "manage_accommodation_units",
        "change_status": "manage_accommodation_units",
    }

    @action(detail=True, methods=["post"])
    def change_status(self, request, pk=None):
        unit = self.get_object()

        new_status = request.data.get("status")
        reason = request.data.get("reason", "")

        if new_status not in AccommodationUnit.Status.values:
            return Response(
                {"status": "Invalid status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_status == unit.status:
            return Response(
                {"status": "The unit already has this status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            old_status = unit.status

            unit.status = new_status
            unit.save(update_fields=["status"])

            UnitStatusHistory.objects.create(
                unit=unit,
                old_status=old_status,
                new_status=new_status,
                changed_by=getattr(request.user, "staffmember", None),
                reason=reason
            )

        return Response({
            "message": "Unit status updated successfully.",
            "old_status": old_status,
            "new_status": new_status
        })

class UnitFacilityViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin, viewsets.ModelViewSet):

    queryset = UnitFacility.objects.select_related("unit")
    serializer_class = UnitFacilitySerializer

    residence_scope_lookup ="unit__flat__floor__building__residence"

    permission_map = {
        "list": "view_accommodation_units",
        "retrieve": "view_accommodation_units",
        "create": "manage_unit_facilities",
        "update": "manage_unit_facilities",
        "partial_update": "manage_unit_facilities",
        "destroy": "manage_unit_facilities",
    }

class UnitStatusHistoryViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin,viewsets.ReadOnlyModelViewSet):

    queryset = UnitStatusHistory.objects.select_related("unit","changed_by",).order_by("-changed_at")
    serializer_class = UnitStatusHistorySerializer

    residence_scope_lookup ="unit__flat__floor__building__residence"

    permission_map = {
        "list": "view_unit_status_history",
        "retrieve": "view_unit_status_history",
    }

class UnitUnavailabilityViewSet(ModelPermissionViewSetMixin,ResidenceScopedViewSetMixin,viewsets.ModelViewSet):
    queryset = UnitUnavailability.objects.select_related("unit")
    serializer_class = UnitUnavailabilitySerializer

    residence_scope_lookup ="unit__flat__floor__building__residence"

    permission_map = {
        "list": "view_accommodation_units",
        "retrieve": "view_accommodation_units",
        "create": "manage_unit_unavailability",
        "update": "manage_unit_unavailability",
        "partial_update": "manage_unit_unavailability",
        "destroy": "manage_unit_unavailability",
    }

