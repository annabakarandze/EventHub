
from datetime import timedelta

import pytest

from django.urls import reverse
from django.utils import timezone

from eventhub.models import Booking, Event, TicketType, Venue

pytestmark = pytest.mark.django_db


def test_event_list_renders_and_contains_event(client, event):
    response = client.get(reverse("event_list"))

    assert response.status_code == 200
    assert event.title.encode() in response.content


def test_event_list_search_filters_by_title(
    client, event, category, venue, user
):
    Event.objects.create(
        title="Different Gathering",
        description="Other event",
        slug="different-gathering",
        category=category,
        venue=venue,
        organizer=user,
        start_at=timezone.now() + timedelta(days=30),
    )

    response = client.get(
        reverse("event_list"),
        {"q": "Test Concert"},
    )

    assert response.status_code == 200
    assert len(response.context["events"]) == 1
    assert response.context["events"][0].title == "Test Concert"


def test_event_detail_renders(client, event):
    response = client.get(
        reverse("event_detail", args=[event.pk])
    )

    assert response.status_code == 200
    assert response.context["event"] == event
    assert response.context["venue_map_url"] is None
    assert b"no valid coordinates" in response.content


def test_event_detail_renders_map_for_venue_coordinates(
    client, event, venue
):
    venue.location = "42.261688, 42.692119"
    venue.save()

    response = client.get(
        reverse("event_detail", args=[event.pk])
    )

    assert response.status_code == 200
    assert "marker=42.261688%2C42.692119" in response.context["venue_map_url"]
    assert b"Test street, Kutaisi" in response.content
    assert response.content.count(b"Test street, Kutaisi") == 2
    assert b"Map data" in response.content
    assert b"<iframe" in response.content


def test_event_detail_omits_map_for_invalid_venue_coordinates(
    client, event, venue
):
    venue.location = "not-a-coordinate"
    venue.save()

    response = client.get(
        reverse("event_detail", args=[event.pk])
    )

    assert response.status_code == 200
    assert response.context["venue_map_url"] is None
    assert b"<iframe" not in response.content


def test_booking_page_renders_for_authenticated_user(
    client, user, event, ticket_type
):
    client.force_login(user)

    response = client.get(reverse("event_book", args=[event.pk]))

    assert response.status_code == 200
    assert response.context["event"] == event


def test_event_create_requires_login(client):
    response = client.get(reverse("event_create"))

    assert response.status_code == 302
    assert "/login/" in response.url


def test_event_create_rejects_ticket_total_over_venue_capacity(
    client, user, category, venue
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Over-capacity Event",
            "description": "More tickets than the venue can hold",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 1,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-quantity_available": 350,
        },
    )

    assert response.status_code == 200
    assert "Total tickets cannot exceed this venue's capacity of 300." in (
        response.context["formset"].non_form_errors()
    )
    assert not Event.objects.filter(title="Over-capacity Event").exists()


def test_event_create_accepts_ticket_total_at_venue_capacity(
    client, user, category, venue
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "At-capacity Event",
            "description": "Ticket total matches venue capacity",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 1,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-quantity_available": venue.capacity,
        },
    )

    assert response.status_code == 302
    event = Event.objects.get(title="At-capacity Event")
    assert event.ticket_type.get().quantity_available == venue.capacity


def test_event_create_accepts_unlimited_tickets_at_unlimited_venue(
    client, user, category
):
    venue = Venue.objects.create(
        name="Open Grounds",
        city="Kutaisi",
        address="Open field",
        capacity=None,
        is_capacity_unlimited=True,
    )
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Unlimited Event",
            "description": "No ticket stock limit",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 1,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-unlimited": "on",
        },
    )

    assert response.status_code == 302
    event = Event.objects.get(title="Unlimited Event")
    assert event.ticket_type.get().quantity_available is None


def test_event_create_rejects_unlimited_tickets_at_finite_venue(
    client, user, category, venue
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Unlimited Stock at Finite Venue",
            "description": "This venue has a fixed capacity",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 1,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-unlimited": "on",
        },
    )

    assert response.status_code == 200
    assert "Unlimited ticket stock is only available at an unlimited-capacity venue." in (
        response.context["formset"].non_form_errors()
    )
    assert not Event.objects.filter(
        title="Unlimited Stock at Finite Venue"
    ).exists()


def test_unlimited_tickets_are_available_for_booking(client, user, event, venue):
    venue.capacity = None
    venue.is_capacity_unlimited = True
    venue.save()
    ticket_type = TicketType.objects.create(
        event=event,
        name=TicketType.NameType.standard,
        price="25.00",
        quantity_available=None,
    )
    client.force_login(user)

    response = client.get(reverse("event_book", args=[event.pk]))

    assert response.status_code == 200
    assert list(
        response.context["form"].fields["ticket_type"].queryset
    ) == [ticket_type]

    detail_response = client.get(
        reverse("event_detail", args=[event.pk])
    )
    assert b"Unlimited available" in detail_response.content

    edit_response = client.get(
        reverse("event_update", args=[event.pk])
    )
    assert edit_response.status_code == 200
    assert edit_response.data["formset"].forms[0]["unlimited"].value()


def test_event_create_shows_form_errors_when_venue_is_missing(
    client, user, category
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Event without a venue",
            "description": "Venue is required",
            "category": category.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 1,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-quantity_available": 10,
        },
    )

    assert response.status_code == 200
    assert "venue" in response.context["form"].errors


def test_event_update_is_restricted_to_organizer(
    client, event, other_user
):
    client.force_login(other_user)

    response = client.get(
        reverse("event_update", args=[event.pk])
    )

    assert response.status_code == 403


def test_event_update_allowed_for_organizer(
    client, event, user
):
    client.force_login(user)

    response = client.get(
        reverse("event_update", args=[event.pk])
    )

    assert response.status_code == 200


def test_event_update_only_renders_existing_ticket_types(
    client, event, user, ticket_type
):
    client.force_login(user)

    response = client.get(
        reverse("event_update", args=[event.pk])
    )

    assert response.status_code == 200
    assert len(response.data["formset"].forms) == 2
    assert response.data["formset"].forms[0].instance == ticket_type
    assert response.data["formset"].forms[1].instance.pk is None


def test_event_create_adds_standard_and_vip_and_booking_uses_selected_price(
    client, user, category, venue
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Standard and VIP Event",
            "description": "Offers two ticket types",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 2,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 0,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-quantity_available": 100,
            "ticket_type-1-name": "VIP",
            "ticket_type-1-price": "40.00",
            "ticket_type-1-quantity_available": 100,
        },
    )

    assert response.status_code == 302
    event = Event.objects.get(title="Standard and VIP Event")
    assert event.ticket_type.count() == 2

    vip_ticket = event.ticket_type.get(name=TicketType.NameType.vip)
    booking_response = client.post(
        reverse("event_book", args=[event.pk]),
        {
            "ticket_type": vip_ticket.pk,
            "quantity": 2,
        },
    )

    assert booking_response.status_code == 302
    booking = Booking.objects.get(event=event, user=user)
    assert booking.total_price == 80
    assert booking.booking_item.get().ticket_type == vip_ticket


def test_event_create_allows_second_ticket_type_to_be_blank(
    client, user, category, venue
):
    client.force_login(user)

    response = client.post(
        reverse("event_create"),
        {
            "title": "Single Ticket Type Event",
            "description": "Only offers standard tickets",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).strftime("%Y-%m-%dT%H:%M"),
            "ticket_type-TOTAL_FORMS": 2,
            "ticket_type-INITIAL_FORMS": 0,
            "ticket_type-MIN_NUM_FORMS": 1,
            "ticket_type-MAX_NUM_FORMS": 1000,
            "ticket_type-0-name": "Standard",
            "ticket_type-0-price": "20.00",
            "ticket_type-0-quantity_available": 100,
            "ticket_type-1-name": "",
            "ticket_type-1-price": "",
            "ticket_type-1-quantity_available": "",
        },
    )

    assert response.status_code == 302, {
        "event_form_errors": response.context["form"].errors,
        "ticket_form_errors": response.context["formset"].errors,
        "ticket_formset_errors": response.context["formset"].non_form_errors(),
        "ticket_form_state": [
            (form.empty_permitted, form.has_changed(), form.changed_data)
            for form in response.context["formset"].forms
        ],
    }
    event = Event.objects.get(title="Single Ticket Type Event")
    assert event.ticket_type.count() == 1


def test_event_create_labels_ticket_type_rows(client, user):
    client.force_login(user)

    response = client.get(reverse("event_create"))

    assert response.status_code == 200
    formset = response.context["formset"]
    assert len(formset.forms) == 2
    assert formset.forms[1].fields["name"].choices[0][0] == ""
    assert b"Ticket Type 1" in response.content
    assert b"Ticket Type 2 (optional)" in response.content


def test_event_delete_requires_organizer(
    client, event, other_user
):
    client.force_login(other_user)

    response = client.get(
        reverse("event_delete", args=[event.pk])
    )

    assert response.status_code == 403


def test_event_delete_allowed_for_organizer(
    client, event, user
):
    client.force_login(user)

    response = client.get(
        reverse("event_delete", args=[event.pk])
    )

    assert response.status_code == 200


def test_booking_cancellation_page_is_owner_restricted(
    client, user, other_user, event, ticket_type
):
    from eventhub.services import create_booking

    booking = create_booking(
        user,
        event,
        ticket_type.pk,
        1
    )

    client.force_login(other_user)

    response = client.post(
        reverse("cancel_booking", args=[booking.pk])
    )

    assert response.status_code == 404