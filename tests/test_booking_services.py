from decimal import Decimal
import pytest
from eventhub.models import Booking, BookingItem, TicketType
from eventhub.services import(BookingItem, create_booking, cancel_booking, BookingError)


pytestmark = pytest.mark.django_db

def test_create_booking_creates_booking_and_item_and_decreases_stock(user, event, ticket_type):
    booking = create_booking(user, event, ticket_type.pk, 3)
    booking.refresh_from_db()
    ticket_type.refresh_from_db()

    item = booking.booking_item.get()

    assert booking.user == user
    assert booking.event == event
    assert booking.status == Booking.Status.confirmed
    assert booking.total_price == Decimal("75.00")
    assert item.quantity == 3
    assert item.unit_price == Decimal("25.00")
    assert ticket_type.quantity_available == 7

def test_create_booking_rejects_zero_quantity(user, event, ticket_type):
    with pytest.raises(BookingError, match="at least 1"):
        create_booking(user, event, ticket_type.pk, 0)

        assert Booking.objects.count() == 0

        ticket_type.refresh_from_db()
        assert ticket_type.quantity_available == 10

def test_create_booking_rejects_negative_quantity(
    user, event, ticket_type
):
    with pytest.raises(BookingError, match="at least 1"):
        create_booking(user, event, ticket_type.pk, -2)

    assert Booking.objects.count() == 0


def test_create_booking_rejects_quantity_over_stock(
    user, event, ticket_type
):
    with pytest.raises(BookingError, match="only 10 ticket"):
        create_booking(user, event, ticket_type.pk, 11)

    assert Booking.objects.count() == 0

    ticket_type.refresh_from_db()
    assert ticket_type.quantity_available == 10


def test_ticket_type_must_belong_to_requested_event(
    user, event, ticket_type, category, venue
):
    from datetime import timedelta
    from django.utils import timezone
    from eventhub.models import Event

    another_event = Event.objects.create(
        title="Another Event",
        description="Different event",
        slug="another-event",
        category=category,
        venue=venue,
        organizer=user,
        start_at=timezone.now() + timedelta(days=20),
    )

    with pytest.raises(TicketType.DoesNotExist):
        create_booking(user, another_event, ticket_type.pk, 1)

    assert Booking.objects.count() == 0


def test_cancel_booking_restores_stock(
    user, event, ticket_type
):
    booking = create_booking(user, event, ticket_type.pk, 4)

    ticket_type.refresh_from_db()
    assert ticket_type.quantity_available == 6

    cancel_booking(booking)

    booking.refresh_from_db()
    ticket_type.refresh_from_db()

    assert booking.status == Booking.Status.cancelled
    assert ticket_type.quantity_available == 10


def test_cancel_booking_twice_does_not_restore_stock_twice(
    user, event, ticket_type
):
    booking = create_booking(user, event, ticket_type.pk, 4)

    cancel_booking(booking)

    with pytest.raises(BookingError, match="already cancelled"):
        cancel_booking(booking)

    ticket_type.refresh_from_db()

    assert ticket_type.quantity_available == 10
    assert BookingItem.objects.filter(booking=booking).count() == 1

