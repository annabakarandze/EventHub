from django.db import transaction
from .models import Booking, BookingItem, TicketType
from django.db.models import F

class BookingError(Exception):
    pass

@transaction.atomic
def create_booking(user, event, ticket_type_id, quantity):
    if quantity < 1:
        raise BookingError("quantity must be at least 1")

    ticket = TicketType.objects.select_for_update().filter(pk=ticket_type_id, event=event).first()

    if ticket is None:
        raise BookingError("That ticket type is unavailable for this event.")

    if quantity > ticket.quantity_available:
        raise BookingError(f"only {ticket.quantity_available} ticket(s) left")

    booking = Booking.objects.create(
        user=user, event=event, status="Confirmed", 
        total_price=ticket.price * quantity,
    )
    BookingItem.objects.create(
        booking=booking, ticket_type=ticket, quantity=quantity, unit_price=ticket.price,
    )
    ticket.quantity_available -= quantity
    ticket.save()
    return booking

@transaction.atomic
def cancel_booking(booking):
    booking = Booking.objects.select_for_update().get(pk=booking.pk)        #lock the booking row so two cancel clicks can't both restore stock
    if booking.status == "Cancelled":
        raise BookingError("already cancelled")
    for item in booking.booking_item.all():
        TicketType.objects.filter(pk=item.ticket_type_id).update(
            quantity_available=F("quantity_available") + item.quantity
        )
    booking.status = "Cancelled"
    booking.save()
    