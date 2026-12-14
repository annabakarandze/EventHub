from django.db import models
from django.utils import timezone
from location_field.models.plain import PlainLocationField
from django.contrib.auth.models import User


# Create your models here.

# Category      name, slug
# Venue         name, city, address, capacity
# Event         title, description, category(FK), venue(FK), organizer(FK User),
#               start_at, is_published, image
# TicketType    event(FK), name (Standard/VIP), price, quantity_available
# Booking       user(FK), event(FK), status (pending/confirmed/cancelled),
#               created_at, total_price
# BookingItem   booking(FK), ticket_type(FK), quantity, unit_price

class Category(models.Model):
    name = models.CharField(max_length=50)
    slug = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.name} {self.slug}"

class Venue(models.Model):
    name = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    address = models.CharField(max_length=50)       
    location = PlainLocationField(based_fields=['city'], zoom=7, null=True, blank=True)
    capacity = models.IntegerField(blank=False)

    def __str__(self):
            return f"{self.name} {self.city} {self.address} {self.location} {self.capacity}"

class Event(models.Model):
    title = models.CharField(max_length=50)
    description = models.CharField(max_length=300)
    slug = models.CharField(max_length=50)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='event')
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name='event')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event', null=True)
    start_at = models.DateTimeField()
    is_published = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to='events/', null=True, blank=True)

    def __str__(self):
            return f"{self.title} {self.description} {self.category} {self.venue} {self.organizer}{self.start_at} {self.is_published}"

class TicketType(models.Model):
    class NameType(models.TextChoices):
        standard = 'Standard'
        vip = 'VIP'
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ticket_type")
    name = models.CharField(max_length=8, choices=NameType.choices, default=NameType.standard)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    quantity_available = models.IntegerField()

    def __str__(self):
            return f"{self.event} {self.name} {self.price} {self.quantity_available}"

class Booking(models.Model):
    class Status(models.TextChoices):
        pending = 'Pending'
        confirmed = 'Confirmed'
        cancelled = 'Cancelled'
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='booking')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='booking')
    status = models.CharField(max_length=9, choices=Status.choices, default=Status.pending)
    created_at = models.DateTimeField(auto_now_add=True)
    total_price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
            return f"{self.event} {self.status} {self.created_at} {self.total_price}"

class BookingItem(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='booking_item')
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE, related_name='booking_item')
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
            return f"{self.booking} {self.ticket_type} {self.quantity} {self.unit_price}"

