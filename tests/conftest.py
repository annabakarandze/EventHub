import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")

import django
django.setup()

import pytest
from datetime import timedelta
from django.contrib.auth.models import User
from django.utils import timezone
from eventhub.models import Category, Venue, Event, TicketType

@pytest.fixture
def user(db):
    return User.objects.create_user(username="anna_test", email="anna@example.com", password="TestPass123!safe")

@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="other_test", email="other@example.com", password="TestPass123!safe")

@pytest.fixture
def venue(db):
    return Venue.objects.create(name="Test Hall", city="Kutaisi", address="Test street", capacity=300)

@pytest.fixture
def category(db):
    return Category.objects.create(
        name="Music",
        slug="music"
    )

@pytest.fixture
def event(db, category, venue, user):
    return Event.objects.create(title="Test Concert", description="Concert for automated tests", slug="test-concert", category=category, venue=venue, organizer=user, start_at=timezone.now() + timedelta(days=10))

@pytest.fixture
def ticket_type(db, event):
    return TicketType.objects.create(event=event, name=TicketType.NameType.standard, price="25.00", quantity_available=10)