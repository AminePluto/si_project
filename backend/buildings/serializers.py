from rest_framework import serializers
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

def is_residence_manager(user):
    return user.groups.filter(name="RESIDENCE_MANAGER").exists()

class ResidenceSerializer(serializers.ModelSerializer):

    class Meta:
        model = Residence
        fields = "__all__"

    def validate_manager(self, manager):
        user = self.context["request"].user

        if is_residence_manager(user):
            if manager.user_id != user.id:
                raise serializers.ValidationError(
                    "You cannot assign a residence to another manager."
                )

        return manager


class BuildingSerializer(serializers.ModelSerializer):

    class Meta:
        model = Building
        fields = "__all__"

    def validate_residence(self, residence):
        user = self.context["request"].user

        if is_residence_manager(user):
            if residence.manager.user_id != user.id:
                raise serializers.ValidationError(
                    "You cannot manage buildings in another residence."
                )

        return residence


class FloorSerializer(serializers.ModelSerializer):

    class Meta:
        model = Floor
        fields = "__all__"

    def validate_building(self, building):
        user = self.context["request"].user

        if is_residence_manager(user):
            if building.residence.manager.user_id != user.id:
                raise serializers.ValidationError(
                    "You cannot manage floors in another residence."
                )

        return building


class FlatSerializer(serializers.ModelSerializer):

    class Meta:
        model = Flat
        fields = "__all__"

    def validate_floor(self, floor):
        user = self.context["request"].user

        if is_residence_manager(user):
            if floor.building.residence.manager.user_id != user.id:
                raise serializers.ValidationError(
                    "You cannot manage flats in another residence."
                )

        return floor


class AccommodationTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = AccommodationType
        fields = "__all__"


class AccommodationUnitSerializer(serializers.ModelSerializer):

    class Meta:
        model = AccommodationUnit
        fields = "__all__"
        read_only_fields = ("created_at","status")

    def validate_flat(self, flat):
        user = self.context["request"].user

        if (
                is_residence_manager(user)
                and flat.floor.building.residence.manager.user_id != user.id
        ):
            raise serializers.ValidationError(
                "You cannot manage units in another residence."
            )

        return flat



class UnitFacilitySerializer(serializers.ModelSerializer):

    class Meta:
        model = UnitFacility
        fields = "__all__"

    def validate_unit(self, unit):
        user = self.context["request"].user

        if (
                is_residence_manager(user)
                and unit.flat.floor.building.residence.manager.user_id != user.id
        ):
            raise serializers.ValidationError(
                "You cannot manage facilities in another residence."
            )

        return unit


class UnitStatusHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = UnitStatusHistory
        fields = "__all__"

    def get_fields(self):
        fields = super().get_fields()

        for field in fields.values():
            field.read_only = True

        return fields



class UnitUnavailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitUnavailability
        fields = "__all__"

    def validate_unit(self, unit):
        user = self.context["request"].user

        if (
            is_residence_manager(user)
            and unit.flat.floor.building.residence.manager.user_id != user.id
        ):
            raise serializers.ValidationError(
                "You cannot manage unavailability in another residence."
            )

        return unit

    def validate(self, attrs):
        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )
        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )
        unit = attrs.get(
            "unit",
            getattr(self.instance, "unit", None)
        )

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "The end date must be later than the start date."
            })

        if unit and start_date and end_date:
            overlapping = UnitUnavailability.objects.filter(
                unit=unit,
                start_date__lt=end_date,
                end_date__gt=start_date
            )

            if self.instance:
                overlapping = overlapping.exclude(pk=self.instance.pk)

            if overlapping.exists():
                raise serializers.ValidationError(
                    "This unit already has an overlapping unavailability period."
                )

        return attrs