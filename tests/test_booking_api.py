
import pytest

from django.urls import reverse
from rest_framework.test import APIClient

from eventhub.models import Booking, BookingItem
from eventhub.services import create_booking

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client():
    return APIClient()


def test_booking_api_requires_authentication(
    api_client, event, ticket_type
):
    response = api_client.post(
        reverse("booking-list"),
        {
            "event": event.pk,
            "ticket_type": ticket_type.pk,
            "quantity": 1,
        },
        format="json",
    )

    assert response.status_code in (401, 403)


def test_booking_api_create_decreases_stock(
    api_client, user, event, ticket_type
):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("booking-list"),
        {
            "event": event.pk,
            "ticket_type": ticket_type.pk,
            "quantity": 2,
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["user"] == user.pk
    assert response.data["event"] == event.pk
    assert response.data["total_price"] == "50.00"

    ticket_type.refresh_from_db()
    assert ticket_type.quantity_available == 8


def test_booking_api_rejects_quantity_over_stock(
    api_client, user, event, ticket_type
):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("booking-list"),
        {
            "event": event.pk,
            "ticket_type": ticket_type.pk,
            "quantity": 11,
        },
        format="json",
    )

    assert response.status_code == 400
    assert Booking.objects.count() == 0

    ticket_type.refresh_from_db()
    assert ticket_type.quantity_available == 10


def test_booking_api_lists_only_current_users_bookings(
    api_client, user, other_user, event, ticket_type
):
    create_booking(user, event, ticket_type.pk, 1)
    create_booking(other_user, event, ticket_type.pk, 1)

    api_client.force_authenticate(user=user)

    response = api_client.get(reverse("booking-list"))

    assert response.status_code == 200

    payload = (
        response.data["results"]
        if isinstance(response.data, dict)
        else response.data
    )

    assert len(payload) == 1
    assert payload[0]["user"] == user.pk


def test_booking_item_api_blocks_direct_create(
    api_client, user, ticket_type
):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("booking_item-list"),
        {
            "booking": 999,
            "ticket_type": ticket_type.pk,
            "quantity": 1,
            "unit_price": "25.00",
        },
        format="json",
    )

    assert response.status_code == 405
    assert BookingItem.objects.count() == 0


def test_booking_api_cancel_restores_stock(
    api_client, user, event, ticket_type
):
    booking = create_booking(user, event, ticket_type.pk, 3)

    api_client.force_authenticate(user=user)

    response = api_client.delete(
        reverse("booking-detail", args=[booking.pk])
    )

    assert response.status_code == 204

    ticket_type.refresh_from_db()
    booking.refresh_from_db()

    assert ticket_type.quantity_available == 10
    assert booking.status == Booking.Status.cancelled


def test_booking_api_cannot_cancel_another_users_booking(
    api_client, user, other_user, event, ticket_type
):
    booking = create_booking(other_user, event, ticket_type.pk, 2)

    api_client.force_authenticate(user=user)

    response = api_client.delete(
        reverse("booking-detail", args=[booking.pk])
    )

    assert response.status_code == 404

    ticket_type.refresh_from_db()
    assert ticket_type.quantity_available == 8
