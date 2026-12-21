
import pytest

from eventhub.serializers import (
    TicketTypeSerializer,
    BookingItemSerializer,
    VenueSerializer,
)
from eventhub.models import Booking, TicketType, Venue
from eventhub.services import create_booking

pytestmark = pytest.mark.django_db


def test_ticket_serializer_rejects_negative_price(event):
    serializer = TicketTypeSerializer(
        data={
            "event": event.pk,
            "name": TicketType.NameType.standard,
            "price": "-1.00",
            "quantity_available": 5,
        }
    )

    assert not serializer.is_valid()
    assert "price" in serializer.errors


def test_ticket_serializer_rejects_negative_stock(event):
    serializer = TicketTypeSerializer(
        data={
            "event": event.pk,
            "name": TicketType.NameType.standard,
            "price": "10.00",
            "quantity_available": -1,
        }
    )

    assert not serializer.is_valid()
    assert "quantity_available" in serializer.errors


def test_ticket_serializer_accepts_unlimited_stock_for_unlimited_venue(
    event, venue
):
    venue.capacity = None
    venue.is_capacity_unlimited = True
    venue.save()

    serializer = TicketTypeSerializer(
        data={
            "event": event.pk,
            "name": TicketType.NameType.standard,
            "price": "10.00",
            "quantity_available": None,
        }
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["quantity_available"] is None


def test_venue_serializer_can_mark_capacity_unlimited():
    serializer = VenueSerializer(
        data={
            "name": "Open Grounds",
            "city": "Kutaisi",
            "address": "Open field",
            "capacity": 500,
            "is_capacity_unlimited": True,
        }
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["capacity"] is None


def test_booking_item_serializer_rejects_zero_quantity(
    user, event, ticket_type
):
    booking = Booking.objects.create(
        user=user,
        event=event,
        total_price="25.00",
    )

    serializer = BookingItemSerializer(
        data={
            "booking": booking.pk,
            "ticket_type": ticket_type.pk,
            "quantity": 0,
            "unit_price": "25.00",
        }
    )

    assert not serializer.is_valid()
    assert "quantity" in serializer.errors


def test_booking_item_serializer_rejects_quantity_over_stock(
    user, event, ticket_type
):
    booking = Booking.objects.create(
        user=user,
        event=event,
        total_price="25.00",
    )

    serializer = BookingItemSerializer(
        data={
            "booking": booking.pk,
            "ticket_type": ticket_type.pk,
            "quantity": 11,
            "unit_price": "25.00",
        }
    )

    assert not serializer.is_valid()
    assert "quantity" in serializer.errors


def test_booking_item_serializer_bookings_count(
    user, event, ticket_type
):
    booking = create_booking(user, event, ticket_type.pk, 1)
    item = booking.booking_item.get()

    serializer = BookingItemSerializer(instance=item)

    assert serializer.data["bookings_count"] == 1
