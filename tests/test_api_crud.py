
from datetime import timedelta

import pytest

from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from eventhub.models import Category, Event

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client():
    return APIClient()


def test_category_api_supports_create_read_update_delete(
    api_client, user
):
    api_client.force_authenticate(user=user)

    # CREATE
    create_response = api_client.post(
        reverse("category-list"),
        {
            "name": "Theatre",
            "slug": "theatre",
        },
        format="json",
    )

    assert create_response.status_code == 201

    category_id = create_response.data["id"]

    # READ
    read_response = api_client.get(
        reverse("category-detail", args=[category_id])
    )

    assert read_response.status_code == 200
    assert read_response.data["name"] == "Theatre"

    # UPDATE
    update_response = api_client.patch(
        reverse("category-detail", args=[category_id]),
        {
            "name": "Drama",
            "slug": "drama",
        },
        format="json",
    )

    assert update_response.status_code == 200
    assert update_response.data["name"] == "Drama"

    # DELETE
    delete_response = api_client.delete(
        reverse("category-detail", args=[category_id])
    )

    assert delete_response.status_code == 204
    assert not Category.objects.filter(pk=category_id).exists()


def test_event_api_create_sets_current_user_as_organizer(
    api_client, user, category, venue
):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("event-list"),
        {
            "title": "API Created Event",
            "description": "Created via REST API test",
            "slug": "api-created-event",
            "category": category.pk,
            "venue": venue.pk,
            "start_at": (
                timezone.now() + timedelta(days=5)
            ).isoformat(),
        },
        format="json",
    )

    assert response.status_code == 201, response.data

    event = Event.objects.get(pk=response.data["id"])

    assert event.organizer == user


def test_event_api_non_organizer_cannot_update_event(
    api_client, event, other_user
):
    api_client.force_authenticate(user=other_user)

    response = api_client.patch(
        reverse("event-detail", args=[event.pk]),
        {
            "title": "Unauthorized title change",
        },
        format="json",
    )

    assert response.status_code == 403

    event.refresh_from_db()

    assert event.title == "Test Concert"

def test_non_organizer_cannot_create_ticket_type(
    api_client, other_user, event
):
    api_client.force_authenticate(user=other_user)

    response = api_client.post(
        reverse("ticket_type-list"),
        {
            "event": event.pk,
            "name": "Standard",
            "price": "20.00",
            "quantity_available": 100,
        },
        format="json",
    )

    assert response.status_code == 403

def test_organizer_can_create_ticket_type(
    api_client, user, event
):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("ticket_type-list"),
        {
            "event": event.pk,
            "name": "Standard",
            "price": "20.00",
            "quantity_available": 100,
        },
        format="json",
    )

    assert response.status_code == 201