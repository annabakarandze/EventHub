from django import forms
from .models import Event
from django.forms import inlineformset_factory
from .models import Event, TicketType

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
    class Meta:
        model = TicketType
        fields = ["name", "price", "quantity_available"]
        widgets = {
            "name": forms.Select(attrs={"class": "form-select"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "quantity_available": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
        }

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return price

    def clean_quantity_available(self):
        quantity = self.cleaned_data["quantity_available"]
        if quantity < 0:
            raise forms.ValidationError("Ticket stock cannot be negative.")
        return quantity

TicketFormSet = inlineformset_factory(
    Event, TicketType, form=TicketTypeForm,
    fields=["name", "price", "quantity_available"],
    extra=1, can_delete=False
)