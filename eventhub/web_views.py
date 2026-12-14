from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import Event, Category, TicketType
from django.db.models import Q
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from .forms import EventForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .services import BookingError, create_booking
from django.shortcuts import render
from .models import Booking
from .services import BookingError, create_booking, cancel_booking
from django.db import transaction
from .forms import EventForm, TicketFormSet
from django import forms

class EventListView(ListView):
    model = Event
    paginate_by = 10
    template_name = "eventhub/event_list.html"
    context_object_name = "events"

    def get_queryset(self):
        qs = Event.objects.select_related("category", "venue").order_by("start_at")
        q = self.request.GET.get("q", "").strip()
        category = self.request.GET.get("category", "")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(venue__city__icontains=q))
        if category:
            qs = qs.filter(category_id=category)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = Category.objects.all()
        ctx["q"] = self.request.GET.get("q", "")
        ctx["current_category"] = self.request.GET.get("category", "")
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx["querystring"] = params.urlencode()
        return ctx

class EventDetailView(DetailView):
    model = Event
    template_name = "eventhub/event_detail.html"
    context_object_name = "event"

class TicketFormsetMixin:
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.POST:
            ctx["formset"] = TicketFormSet(self.request.POST, instance=self.object)
        else:
            ctx["formset"] = TicketFormSet(instance=self.object)
        return ctx
    def form_valid(self, form):
        formset = self.get_context_data()["formset"]
        if not formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        with transaction.atomic():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
        return redirect(self.get_success_url())

class EventCreateView(LoginRequiredMixin, TicketFormsetMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = "eventhub/event_form.html"
    success_url = reverse_lazy("event_list")

    def form_valid(self, form):
        form.instance.organizer = self.request.user
        return super().form_valid(form)

class OrganizerRequireMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.get_object().organizer == self.request.user     #if not organizer, 403

class EventUpdateView(OrganizerRequireMixin, TicketFormsetMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = "eventhub/event_form.html"
    success_url = reverse_lazy("event_list")

class EventDeleteView(OrganizerRequireMixin, DeleteView):
    model = Event
    template_name = "eventhub/event_confirm_delete.html"
    success_url = reverse_lazy("event_list")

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
            request.user, event, int(request.POST["ticket_type"]), int(request.POST["quantity"]), 
        )
        messages.success(request, "booking confirmed")
    except (BookingError, TicketType.DoesNotExist, ValueError, KeyError) as e:
        messages.error(request, str(e) or "invalid booking")
    return redirect("event_detail", pk=pk)

@login_required
def my_bookings(request):
    bookings = (Booking.objects.filter(user=request.user)
                .select_related("event")
                .prefetch_related("booking_item__ticket_type")
                .order_by("-created_at"))
    return render(request, "eventhub/my_bookings.html", {"bookings": bookings})

@login_required
@require_POST
def cancel_booking_view(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)      #no one can cancel smoeone else's booking by guessing the id, they will get 404
    try:
        cancel_booking(booking)
        messages.success(request, "booking cancelled")
    except BookingError as e:
        messages.error(request, str(e))
    return redirect("my_bookings")
