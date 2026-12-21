from django.db import models
from django.utils import timezone
from location_field.models.plain import PlainLocationField
from django.contrib.auth.models import User
from django.db.models import Q
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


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
        return f"{self.name}"

class Venue(models.Model):
    name = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    address = models.CharField(max_length=50)       
    location = PlainLocationField(based_fields=['city'], zoom=7, null=True, blank=True)
    capacity = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )
    is_capacity_unlimited = models.BooleanField(default=False)

    class Meta:
         constraints = [
             models.CheckConstraint(
                 condition=(
                     Q(is_capacity_unlimited=True, capacity__isnull=True)
                     | Q(is_capacity_unlimited=False, capacity__gte=1)
                 ),
                 name="venue_capacity_valid",
             )
         ]

    def clean(self):
        if self.is_capacity_unlimited:
            self.capacity = None
        elif self.capacity is None:
            raise ValidationError({
                "capacity": "Enter a capacity or mark this venue as unlimited."
            })

    def __str__(self):
            return f"{self.name}, {self.city}"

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
            return f"{self.title}"

class TicketType(models.Model):
    class NameType(models.TextChoices):
        standard = 'Standard'
        vip = 'VIP'
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ticket_type")
    name = models.CharField(max_length=8, choices=NameType.choices, default=NameType.standard)
    price = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(0)])
    quantity_available = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    class Meta:
         constraints = [models.CheckConstraint(condition=Q(quantity_available__gte=0) | Q(quantity_available__isnull=True), name="ticket_stock_nonnegative"),
                        models.CheckConstraint(condition=Q(price__gte=0), name="ticket_price_nonnegative")]

    def clean(self):
        if (
            self.quantity_available is None
            and self.event_id
            and not self.event.venue.is_capacity_unlimited
        ):
            raise ValidationError({
                "quantity_available": (
                    "Unlimited ticket stock requires an unlimited-capacity venue."
                )
            })

    def __str__(self):
            return f"{self.name} - {self.price}"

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
            return f"booking #{self.pk} - {self.status}"

class BookingItem(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='booking_item')
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE, related_name='booking_item')
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
         constraints = [models.CheckConstraint(condition=Q(quantity__gte=1), name="booking_item_quantity_positive")]

    def __str__(self):
            return f"{self.ticket_type.name} x {self.quantity}"

