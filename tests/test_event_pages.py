
from datetime import timedelta

import pytest

from django.urls import reverse
from django.utils import timezone

from eventhub.models import Event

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