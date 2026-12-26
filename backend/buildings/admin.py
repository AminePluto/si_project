from django.contrib import admin

from buildings.models import Building,Floor,Flat,Residence,Accommodation_type,Accommodation_unit,unit_status_history,unit_facility,unit_unavailablity

# Register your models here.

admin.site.register(Building)
admin.site.register(Floor)
admin.site.register(Flat)
admin.site.register(Residence)
admin.site.register(Accommodation_type)
admin.site.register(Accommodation_unit)
admin.site.register(unit_status_history)
admin.site.register(unit_facility)
admin.site.register(unit_unavailablity)