# from django.db.models import Q
from django.core.paginator import Paginator
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db import transaction
from django import forms

from rest_framework.viewsets import ModelViewSet
from rest_framework.renderers import TemplateHTMLRenderer
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Event, Category, TicketType, Booking
from .forms import EventForm, TicketFormSet
from .services import BookingError, create_booking, cancel_booking
from .serializers import EventSerializer
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from .permissions import IsOrganizerOrReadOnly


class EventPageViewSet(ModelViewSet):
    queryset = Event.objects.all()
    renderer_classes = [TemplateHTMLRenderer]

    def list(self, request):
        # events = Event.objects.filter(is_published__isnull=True)
        events = Event.objects.all()
        return Response(
            {"events": events},
            template_name="eventhub/event_list.html"
        )

    def retrieve(self, request, pk=None):
        event = self.get_object()
        return Response(
            {"event": event},
            template_name="eventhub/event_detail.html"
        )

    @action(detail=False, methods=["get", "post"], url_path="create")
    def create_event(self, request):
        if not request.user.is_authenticated:
            return redirect("login")

        form = EventForm(request.POST or None, request.FILES or None)
        formset = TicketFormSet(
            request.POST or None,
            request.FILES or None
        )

        if request.method == "POST":
            if form.is_valid() and formset.is_valid():
                with transaction.atomic():
                    event = form.save(commit=False)
                    event.organizer = request.user
                    event.save()

                    formset.instance = event
                    formset.save()

                return redirect("event-list")

        return Response(
            {"form": form, "formset": formset},
            template_name="eventhub/event_form.html"
        )

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="edit",
        permission_classes=[IsAuthenticated, IsOrganizerOrReadOnly]
    )
    def edit_event(self, request, pk=None):
        event = self.get_object()

        form = EventForm(
            request.POST or None,
            request.FILES or None,
            instance=event
        )
        formset = TicketFormSet(
            request.POST or None,
            request.FILES or None,
            instance=event
        )

        if request.method == "POST":
            if form.is_valid() and formset.is_valid():
                with transaction.atomic():
                    form.save()
                    formset.save()

                return redirect("event-detail", pk=event.pk)

        return Response(
            {"form": form, "formset": formset, "event": event},
            template_name="eventhub/event_form.html"
        )

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="delete",
        permission_classes=[IsAuthenticated, IsOrganizerOrReadOnly]
    )
    def delete_event(self, request, pk=None):
        event = self.get_object()

        if request.method == "POST":
            event.delete()
            return redirect("event-list")

        return Response(
            {"event": event},
            template_name="eventhub/event_confirm_delete.html"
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
def booking_page(request, pk):
    event = get_object_or_404(Event, pk=pk)

    form = BookingForm()
    form.fields["ticket_type"].queryset = TicketType.objects.filter(
        event=event,
        quantity_available__gt=0
    )

    return render(request, "eventhub/booking_form.html", {
        "event": event,
        "form": form
    })


@login_required
@require_POST
def book_event(request, pk):
    event = get_object_or_404(Event, pk=pk)

    try:
        create_booking(
            request.user,
            event,
            int(request.POST["ticket_type"]),
            int(request.POST["quantity"])
        )
        messages.success(request, "booking confirmed")

    except (BookingError, TicketType.DoesNotExist, ValueError, KeyError) as error:
        messages.error(request, str(error) or "invalid booking")

    return redirect("event_detail", pk=pk)


@login_required
def my_bookings(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related("event")
        .prefetch_related("booking_item__ticket_type")
        .order_by("-created_at")
    )

    return render(request, "eventhub/my_bookings.html", {
        "bookings": bookings
    })


@login_required
@require_POST
def cancel_booking_view(request, pk):
    booking = get_object_or_404(
        Booking, pk=pk, user=request.user
    )

    try:
        cancel_booking(booking)
        messages.success(request, "booking cancelled")

    except BookingError as error:
        messages.error(request, str(error))

    return redirect("my_bookings")
