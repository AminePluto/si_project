from django.contrib import admin

from buildings.models import Building,Floor,Flat,Residence,AccommodationType,AccommodationUnit,UnitStatusHistory,UnitFacility,UnitUnavailability

# Register your models here.

admin.site.register(Building)
admin.site.register(Floor)
admin.site.register(Flat)
admin.site.register(Residence)
admin.site.register(AccommodationType)
admin.site.register(AccommodationUnit)
admin.site.register(UnitStatusHistory)
admin.site.register(UnitFacility)
admin.site.register(UnitUnavailability)