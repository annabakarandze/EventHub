from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.forms import BaseInlineFormSet, inlineformset_factory
from .models import Booking, BookingItem, Event, TicketType

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        # fields = ["title", "slug", "description", "category", "venue", "start_at", "image"]
        fields = ["title", "description", "category", "venue", "start_at", "image"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "slug": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "venue": forms.Select(attrs={"class": "form-select"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "start_at": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M"
            ),
            # "is_published": forms.DateTimeInput(
            #     attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M"
            # ),
        }

class TicketTypeForm(forms.ModelForm):
    unlimited = forms.BooleanField(
        label="Unlimited quantity",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    quantity_available = forms.IntegerField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "0"}
        ),
    )

    class Meta:
        model = TicketType
        fields = ["name", "price", "quantity_available", "unlimited"]
        widgets = {
            "name": forms.Select(attrs={"class": "form-select"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["name"] = ""
            self.fields["name"].choices = [
                ("", "Select a ticket type"),
                *self.fields["name"].choices,
            ]
        self.fields["unlimited"].initial = bool(
            self.instance.pk and self.instance.quantity_available is None
        )

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return price

    def clean_quantity_available(self):
        quantity = self.cleaned_data["quantity_available"]
        if quantity is not None and quantity < 0:
            raise forms.ValidationError("Ticket stock cannot be negative.")
        return quantity

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("unlimited"):
            cleaned_data["quantity_available"] = None
        elif cleaned_data.get("quantity_available") is None:
            self.add_error(
                "quantity_available",
                "Enter a quantity or select Unlimited quantity.",
            )
        return cleaned_data

class TicketTypeFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        if self.instance.venue_id is None:
            return
        venue = self.instance.venue

        has_unlimited_tickets = any(
            form.cleaned_data.get("unlimited", False)
            for form in self.forms
            if form.cleaned_data
        )
        if has_unlimited_tickets and not venue.is_capacity_unlimited:
            raise ValidationError(
                "Unlimited ticket stock is only available at an "
                "unlimited-capacity venue."
            )
        if venue.is_capacity_unlimited:
            return

        available_tickets = sum(
            form.cleaned_data.get("quantity_available") or 0
            for form in self.forms
            if form.cleaned_data
        )
        booked_tickets = 0
        if self.instance.pk:
            booked_tickets = (
                BookingItem.objects.filter(booking__event=self.instance)
                .exclude(booking__status=Booking.Status.cancelled)
                .aggregate(total=Sum("quantity"))["total"]
                or 0
            )

        if available_tickets + booked_tickets > venue.capacity:
            raise ValidationError(
                f"Total tickets cannot exceed this venue's capacity of "
                f"{venue.capacity}."
            )


def make_ticket_formset(*, extra):
    return inlineformset_factory(
        Event, TicketType, form=TicketTypeForm,
        formset=TicketTypeFormSet,
        extra=extra,
        min_num=1,
        validate_min=True,
        can_delete=False,
    )


TicketFormSet = make_ticket_formset(extra=1)


def make_ticket_edit_formset(event, *args, **kwargs):
    existing_types = set(
        event.ticket_type.values_list("name", flat=True)
    )
    supported_types = {
        value for value, _label in TicketType.NameType.choices
    }
    missing_types = supported_types - existing_types
    formset_class = make_ticket_formset(extra=len(missing_types))
    return formset_class(*args, instance=event, **kwargs)
