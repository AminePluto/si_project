from rest_framework.routers import DefaultRouter
from .views import (
    ResidenceViewSet,
    BuildingViewSet,
    FloorViewSet,
    FlatViewSet,
    AccommodationTypeViewSet,
    AccommodationUnitViewSet,
    UnitFacilityViewSet,
    UnitStatusHistoryViewSet,
    UnitUnavailabilityViewSet,
)

router = DefaultRouter()

router.register("residences", ResidenceViewSet)
router.register("buildings", BuildingViewSet)
router.register("floors", FloorViewSet)
router.register("flats", FlatViewSet)
router.register("accommodation-types", AccommodationTypeViewSet)
router.register("accommodation-units", AccommodationUnitViewSet)
router.register("unit-facilities", UnitFacilityViewSet)
router.register("unit-status-history", UnitStatusHistoryViewSet)
router.register("unit-unavailability", UnitUnavailabilityViewSet)

urlpatterns = router.urls