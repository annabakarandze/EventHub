from django.db import transaction
from django.db.models import F, Sum
from .models import Booking, BookingItem, Event, TicketType

class BookingError(Exception):
    pass

@transaction.atomic
def create_booking(user, event, ticket_type_id, quantity):
    if quantity < 1:
        raise BookingError("quantity must be at least 1")

    event = Event.objects.select_for_update().get(pk=event.pk)
    ticket = TicketType.objects.select_for_update().get(
        pk=ticket_type_id,
        event=event,
    )

    if ticket.quantity_available is None and not event.venue.is_capacity_unlimited:
        raise BookingError(
            "Unlimited ticket stock requires an unlimited-capacity venue."
        )

    if (
        ticket.quantity_available is not None
        and quantity > ticket.quantity_available
    ):
        raise BookingError(f"only {ticket.quantity_available} ticket(s) left")

    if not event.venue.is_capacity_unlimited:
        booked_quantity = (
            BookingItem.objects.filter(booking__event=event)
            .exclude(booking__status=Booking.Status.cancelled)
            .aggregate(total=Sum("quantity"))["total"]
            or 0
        )
        if booked_quantity + quantity > event.venue.capacity:
            raise BookingError(
                f"This event has reached its venue capacity of "
                f"{event.venue.capacity}."
            )

    booking = Booking.objects.create(
        user=user, event=event, status="Confirmed", 
        total_price=ticket.price * quantity,
    )
    BookingItem.objects.create(
        booking=booking, ticket_type=ticket, quantity=quantity, unit_price=ticket.price,
    )
    if ticket.quantity_available is not None:
        ticket.quantity_available -= quantity
        ticket.save()
    return booking

@transaction.atomic
def cancel_booking(booking):
    booking = Booking.objects.select_for_update().get(pk=booking.pk)        #lock the booking row so two cancel clicks can't both restore stock
    if booking.status == "Cancelled":
        raise BookingError("already cancelled")
    for item in booking.booking_item.all():
        TicketType.objects.filter(
            pk=item.ticket_type_id,
            quantity_available__isnull=False,
        ).update(
            quantity_available=F("quantity_available") + item.quantity
        )
    booking.status = "Cancelled"
    booking.save()
    