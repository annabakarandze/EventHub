from rest_framework import serializers
from .models import *
from django.utils import timezone

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"

class VenueSerializer(serializers.ModelSerializer):
    venue_city = serializers.SerializerMethodField()        #venues saxeli da qalaqi ertad ro gamochndes

    class Meta:
        model = Venue
        # fields = ["name", "city"] 
        fields = "__all__"

    def get_venue_city(self, obj):
        return f"{obj.name} {obj.city}"  

       

class EventSerializer(serializers.ModelSerializer):
    event_age = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = "__all__"  
        read_only_fields = ["organizer"]

    def get_event_age(self, obj):
        return (timezone.now() - obj.is_published).days

class BookingItemSerializer(serializers.ModelSerializer):
    bookings_count = serializers.SerializerMethodField()

    class Meta:
        model = BookingItem
        fields = "__all__"
        read_only_fields = ["unit_price"]

    def get_bookings_count(self, obj):
        # A BookingItem belongs to one Booking; use the reverse related manager.
        return obj.booking.booking_item.count()

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def validate(self, attrs):
        ticket_type = attrs.get("ticket_type", self.instance.ticket_type if self.instance else None)
        quantity = attrs.get("quantity", self.instance.quantity if self.instance else None)
        if ticket_type and quantity is not None:
            available = ticket_type.quantity_available
            if self.instance and self.instance.ticket_type_id == ticket_type.id:
                available += self.instance.quantity
            if quantity > available:
                raise serializers.ValidationError({
                    "quantity": f"Requested quantity exceeds available ticket stock ({available})."
                })
        return attrs

class TicketTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketType
        fields = "__all__"

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def validate_quantity_available(self, value):
        if value < 0:
            raise serializers.ValidationError("Available stock cannot be negative.")
        return value

class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = "__all__"
        read_only_fields = ["user"]
