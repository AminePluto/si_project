from django.db import models

# Create your models here.

class Building(models.Model):
    name = models.CharField(max_length=100)

class Floor(models.Model):
    building = models.ForeignKey(Building, on_delete=models.CASCADE)
    floor_number = models.IntegerField()

class Flat(models.Model):
    floor = models.ForeignKey(Floor, on_delete=models.CASCADE)
    flat_number = models.IntegerField()

class Residence(models.Model):
    building = models.ForeignKey(Building, on_delete=models.CASCADE)
    code = models.IntegerField()
    name = models.CharField(max_length=100)
    address = models.TextField()
    borough = models.CharField(max_length=100)
    postcode = models.CharField(max_length=20)
    latitude = models.FloatField()
    longitude = models.FloatField()
    telephone = models.TextField()
    email = models.TextField()
    # manager id
    status = models.TextField()

class Accommodation_type(models.Model):
    name = models.CharField(max_length=100)

class Accommodation_unit(models.Model):
    code = models.IntegerField()
    flat_id = models.ForeignKey(Flat, on_delete=models.CASCADE)
    type_id = models.ForeignKey(Accommodation_type, on_delete=models.CASCADE)
    room_number = models.IntegerField()
    capacity = models.IntegerField()
    floor_area = models.IntegerField()
    description = models.TextField()
    private_bathroom = models.BooleanField()
    furnished = models.BooleanField()
    accessible = models.BooleanField()
    status = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)



class unit_status_history(models.Model):
    unit_id = models.ForeignKey(Accommodation_unit, on_delete=models.CASCADE)
    old_status = models.CharField(max_length=100)
    new_status = models.CharField(max_length=100)
    #changed_by
    changed_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField()

class unit_facility(models.Model):
    unit_id = models.ForeignKey(Accommodation_unit, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

class unit_unavailablity(models.Model):
    unit_id = models.ForeignKey(Accommodation_unit, on_delete=models.CASCADE)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    reason = models.TextField()

