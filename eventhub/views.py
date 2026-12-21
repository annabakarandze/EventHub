import math
from urllib.parse import urlencode

from django.shortcuts import render
from rest_framework.viewsets import ModelViewSet
from .models import *
from .serializers import *
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.shortcuts import get_object_or_404
from .services import create_booking, BookingError
from .models import TicketType
from .permissions import IsOrganizerOrReadOnly
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect
from django import forms
from django.db.models import Q
from .permissions import IsOrganizerOrReadOnly, IsAdminOrReadOnly, IsTicketTypeOrganizerOrReadOnly

class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = Category.objects.all().order_by("name")
        name = self.request.query_params.get("name", "").strip()

        if name:
            queryset = queryset.filter(name__icontains=name)

        return queryset

class VenueViewSet(ModelViewSet):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer
    permission_classes = [IsAdminOrReadOnly]

class EventViewSet(ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    
    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    permission_classes = [IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]

    def destroy(self, request, *args, **kwargs):
        event = self.get_object()

        if event.booking.exists():
            return Response(
                {
                    "detail": (
                        "this event has existing bookings "
                        "and cannot be deleted."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

        return super().destroy(request, *args, **kwargs)

class TicketTypeViewSet(ModelViewSet):
    queryset = TicketType.objects.select_related(
        "event",
        "event__organizer"
    )
    serializer_class = TicketTypeSerializer

    permission_classes = [
        IsAuthenticatedOrReadOnly,
        IsTicketTypeOrganizerOrReadOnly
    ]

class BookingViewSet(ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("event").prefetch_related("booking_item")

    def create(self, request, *args, **kwargs):
        # Booking creation must pass through the atomic stock-locking service.
        try:
            event_id = int(request.data.get("event"))
            ticket_type_id = int(request.data.get("ticket_type"))
            quantity = int(request.data.get("quantity"))
            event = get_object_or_404(Event, pk=event_id)
            booking = create_booking(request.user, event, ticket_type_id, quantity)
        except (TypeError, ValueError, KeyError, BookingError, TicketType.DoesNotExist) as exc:
            return Response({"detail": str(exc) or "Invalid booking request."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(booking)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        return Response({"detail": "Bookings cannot be edited. Cancel and create a new booking."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        return Response({"detail": "Bookings cannot be edited. Cancel and create a new booking."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        booking = self.get_object()
        try:
            from .services import cancel_booking
            cancel_booking(booking)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)

class BookingItemViewSet(ModelViewSet):
    serializer_class = BookingItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return BookingItem.objects.filter(booking__user=self.request.user).select_related("booking", "ticket_type")

    def create(self, request, *args, **kwargs):
        return Response({"detail": "Booking items are created only through booking creation."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def update(self, request, *args, **kwargs):
        return Response({"detail": "Booking items cannot be edited directly."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        return Response({"detail": "Booking items cannot be edited directly."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        return Response({"detail": "Booking items cannot be deleted directly; cancel the booking."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

# html frontend views

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import redirect
from django.contrib import messages



def frontend_event_list(request):
    query = request.GET.get("q", "").strip()

    events = Event.objects.select_related(
        "category",
        "venue",
        "organizer"
    ).order_by("-start_at")

    if query:
        events = events.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query)
        )

    paginator = Paginator(events, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "eventhub/event_list.html",
        {
            "events": page_obj,
            "page_obj": page_obj,
            "is_paginated": page_obj.has_other_pages(),
            "query": query,
        }
    )

def frontend_event_detail(request, pk):
    event = get_object_or_404(
        Event.objects.select_related(
            "venue",
            "category",
            "organizer",
        ).prefetch_related("ticket_type"),
        pk=pk
    )

    map_url = _venue_map_url(event.venue.location)
    return render(request, "eventhub/event_detail.html", {
        "event": event,
        "venue_map_url": map_url,
        "venue_map_message": (
            None
            if map_url
            else "A map is unavailable because this venue has no valid coordinates."
        ),
    })


def _venue_map_url(location):
    if not location:
        return None

    try:
        latitude_text, longitude_text = location.split(",")
        latitude = float(latitude_text.strip())
        longitude = float(longitude_text.strip())
    except (AttributeError, ValueError):
        return None

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        return None

    bbox = ",".join(
        f"{coordinate:.6f}"
        for coordinate in (
            max(-180, longitude - 0.01),
            max(-90, latitude - 0.01),
            min(180, longitude + 0.01),
            min(90, latitude + 0.01),
        )
    )
    marker = f"{latitude:.6f},{longitude:.6f}"
    query = urlencode({
        "bbox": bbox,
        "layer": "mapnik",
        "marker": marker,
    })
    return f"https://www.openstreetmap.org/export/embed.html?{query}"


@login_required
def frontend_my_bookings(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related("event")
        .prefetch_related("booking_item__ticket_type")
        .order_by("-created_at")
    )

    return render(
        request,
        "eventhub/my_bookings.html",
        {
            "bookings": bookings
        }
    )

class BookingForm(forms.Form):
    ticket_type = forms.ModelChoiceField(
        queryset=TicketType.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"})
    )

    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "min": 1
        })
    )


@login_required
def frontend_event_book(request, pk):
    event = get_object_or_404(Event, pk=pk)

    form = BookingForm(request.POST or None)
    form.fields["ticket_type"].queryset = TicketType.objects.filter(
        event=event,
    ).filter(
        Q(quantity_available__gt=0)
        | Q(quantity_available__isnull=True)
    )

    if request.method == "POST" and form.is_valid():
        try:
            booking = create_booking(
                request.user,
                event,
                form.cleaned_data["ticket_type"].pk,
                form.cleaned_data["quantity"]
            )
            messages.success(request, "Your booking was successful!")
            return redirect("my_bookings")

        except (BookingError, TicketType.DoesNotExist) as exc:
            form.add_error(None, str(exc))

    return render(request, "eventhub/booking_form.html", {
        "event": event,
        "form": form
    })