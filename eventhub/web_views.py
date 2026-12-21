from django.contrib import messages
# from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
# from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Event, Booking
from .forms import EventForm, TicketFormSet, make_ticket_edit_formset
from .services import cancel_booking, BookingError
from .permissions import IsEventOrganizer
from rest_framework.renderers import TemplateHTMLRenderer


class EventPageViewSet(ModelViewSet):
    queryset = Event.objects.all()
    renderer_classes = [TemplateHTMLRenderer]

    def get_permissions(self):
        if self.action == "create_event":
            return [IsAuthenticated()]

        if self.action in ["edit_event", "delete_event"]:
            return [
                IsAuthenticated(),
                IsEventOrganizer()
            ]

        return [AllowAny()]

    def create_event(self, request):
        form = EventForm(
            request.POST or None,
            request.FILES or None
        )

        formset = TicketFormSet(
            request.POST or None,
            request.FILES or None
        )

        if request.method == "POST":
            form_is_valid = form.is_valid()
            formset.instance = form.instance
            formset_is_valid = formset.is_valid()
            if form_is_valid and formset_is_valid:
                with transaction.atomic():
                    event = form.save(commit=False)
                    event.organizer = request.user
                    event.save()

                    formset.instance = event
                    formset.save()

                messages.success(request, "Event created successfully.")
                return redirect("event_detail", pk=event.pk)

        return self.render_form(
            request,
            form,
            formset
        )

    def edit_event(self, request, pk=None):
        event = self.get_object()

        form = EventForm(
            request.POST or None,
            request.FILES or None,
            instance=event
        )

        formset = make_ticket_edit_formset(
            event,
            request.POST or None,
            request.FILES or None,
        )

        if request.method == "POST":
            form_is_valid = form.is_valid()
            formset.instance = form.instance
            formset_is_valid = formset.is_valid()
            if form_is_valid and formset_is_valid:
                with transaction.atomic():
                    form.save()
                    formset.save()

                messages.success(request, "Event updated successfully.")
                return redirect("event_detail", pk=event.pk)

        return self.render_form(
            request,
            form,
            formset,
            event
        )

    def delete_event(self, request, pk=None):
        event = self.get_object()

        if request.method == "POST":
            if event.booking.exists():
                messages.error(
                    request, "this event has existing bookings and cannot be deleted")
                return redirect("event_detail", pk=event.pk)
            event.delete()
            messages.success(request, "Event deleted successfully.")
            return redirect("event_list")

        from rest_framework.response import Response

        return Response(
            {"event": event},
            template_name="eventhub/event_confirm_delete.html"
        )

    def render_form(self, request, form, formset, event=None):
        from rest_framework.response import Response

        return Response(
            {
                "form": form,
                "formset": formset,
                "event": event
            },
            template_name="eventhub/event_form.html"
        )


@login_required
@require_POST
def cancel_booking_view(request, pk):
    booking = get_object_or_404(
        Booking,
        pk=pk,
        user=request.user
    )

    try:
        cancel_booking(booking)
        messages.success(request, "Booking cancelled successfully.")

    except BookingError as error:
        messages.error(request, str(error))

    return redirect("my_bookings")
